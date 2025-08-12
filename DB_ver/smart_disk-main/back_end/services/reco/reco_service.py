# back_end/services/reco/reco_service.py
from flask import Blueprint, request, jsonify
from back_end.extensions import mysql
from .vivogpt_client import ask_vivo
import json, math, datetime
from collections import defaultdict
from math import exp
import os

reco_bp = Blueprint('reco', __name__, url_prefix='/api')


def _get_user_profile(cur, account):
    cur.execute("""SELECT subjects, grade, goal FROM sh_user WHERE account_number=%s""", (account,))
    u = cur.fetchone()
    if not u: return {}
    subs = u.get('subjects')
    if isinstance(subs, (str, bytes)):
        try: subs = json.loads(subs)
        except: subs = None
    return {'subjects': subs or [], 'grade': u.get('grade') or '', 'goal': u.get('goal') or ''}

def _recent_hot(cur, limit=200):
    cur.execute("""
      SELECT
        id, title, description, full_description,
        cover_url,                      -- ✅ 补上封面
        subject, grade, tags,
        click_count, like_count, favorite_count,
        created_at                      -- ✅ 可选：前端用到发布时间
      FROM sh_resource
      WHERE created_at >= DATE_SUB(NOW(), INTERVAL 60 DAY)
      ORDER BY (click_count + 2*favorite_count + 3*like_count) DESC
      LIMIT %s
    """, (limit,))
    return list(cur.fetchall())


def _match_score(r, prof, feedback=None):
    s = 0.0
    # 画像命中
    if prof['grade'] and r.get('grade') == prof['grade']: s += 4
    if prof['subjects'] and r.get('subject') in prof['subjects']: s += 5

    # 目标词（中考/高考/竞赛/备课…）
    goal = (prof.get('goal') or '')
    if goal:
        text = f"{r.get('title','')} {r.get('description','')} {r.get('full_description','')}"
        if goal in text: s += 2

    # === 新增：基于反馈画像的偏置（轻量） ===
    if feedback:
        if r.get('subject') in set(feedback.get('top_subjects', [])): s += 1.5
        if r.get('grade') in set(feedback.get('top_grades', [])):     s += 1.0
        # tags 命中
        tags = r.get('tags')
        if isinstance(tags, (bytes, str)):
            try: tags = json.loads(tags)
            except: tags = None
        if isinstance(tags, list):
            hit = len(set(tags) & set(feedback.get('top_tags', [])))
            s += min(2.0, 0.5 * hit)

    # 人气轻权重
    s += min(5, (r.get('like_count',0)*0.3 + r.get('favorite_count',0)*0.5 + r.get('click_count',0)*0.05))
    return s

def _build_llm_prompt(user_profile, candidates, feedback=None):
    """
    为了可解析，约定 LLM 输出严格 JSON：{"ranked_ids":[1,5,9,...]}

        feedback 形如：
    {
      "top_subjects": [...],
      "top_grades": [...],
      "top_tags": [...],
      "fewshot_titles": [...]
    }

    """
    tops = []
    for r in candidates[:40]:  # 控制上下文长度
        tops.append({
            "id": r["id"],
            "title": r.get("title",""),
            "subject": r.get("subject",""),
            "grade": r.get("grade",""),
            "desc": (r.get("description") or "")[:120]
        })
    p = {
        "instruction": (
            "你是教研助手，请基于用户画像与候选资源，返回最相关的资源 id 排序。"
            "只输出 JSON：{\"ranked_ids\":[...]}，不要多余文字。"
            "排序原则：先匹配学科/年级，再兼顾用户目标（如高考/中考/竞赛/备课），"
            "最后参考描述语义相关性与通用人气。"
        ),
        "user_profile": user_profile,
        "user_feedback": feedback or {},  # 新增：行为提炼画像
        "positive_examples": feedback.get("fewshot_titles", []) if feedback else [],
        "candidates": tops
    }
    return json.dumps(p, ensure_ascii=False)

def _safe_parse_ids(text):
    try:
        obj = json.loads(text)
        if isinstance(obj, dict) and isinstance(obj.get('ranked_ids'), list):
            return [int(x) for x in obj['ranked_ids'] if str(x).isdigit()]
    except Exception:
        pass
    return []

def _fix_cover_url(r: dict):
    url = (r.get('cover_url') or '').strip()
    if url and not url.startswith(('http://','https://','/')):
        url = '/' + url
    r['cover_url'] = url
    # 也把 created_at 转成字符串，避免某些环境 jsonify 对 datetime 报错
    if 'created_at' in r and r['created_at'] is not None:
        r['created_at'] = str(r['created_at'])
    return r


@reco_bp.route('/recommend', methods=['GET'])
def recommend():
    account = request.args.get('account_number', '').strip()

    # 新增：解析 exclude 参数（逗号分隔的 id）
    ex = (request.args.get('exclude') or '').strip()
    exclude_ids = set()
    if ex:
        for x in ex.split(','):
            x = x.strip()
            if x.isdigit():
                exclude_ids.add(int(x))

    # ✅ 统一钳制：最多 10，最少 3，默认 6
    try:
        req_size = int(request.args.get('size', 6))
    except Exception:
        req_size = 6
    size = max(3, min(req_size, 10))
    cur = mysql.connection.cursor()
    prof = _get_user_profile(cur, account)
    # ✅ 只拿有封面的，避免布局异常
    cur.execute("""
                SELECT id,
                       title,
                       description,
                       full_description,
                       cover_url,
                       subject,
                       grade,
                       tags,
                       click_count,
                       like_count,
                       favorite_count,
                       created_at
                FROM sh_resource
                WHERE cover_url IS NOT NULL
                  AND cover_url <> ''
                  AND created_at >= DATE_SUB(NOW(), INTERVAL 60 DAY)
                ORDER BY (click_count + 2 * favorite_count + 3 * like_count) DESC LIMIT 200
                """)
    pool = list(cur.fetchall())
    events = _recent_events(cur, account, hours=24 * 60)  # 近60天
    feedback = _build_feedback_profile(events)


    # 规则初筛 + 打分（降低 LLM 负担）
    scored = []
    for r in pool:
        s = _match_score(r, prof, feedback=feedback)
        if (prof['subjects'] and r.get('subject') in prof['subjects']) or \
                (prof['grade'] and r.get('grade') == prof['grade']) or s >= 2:
            scored.append((s, r))

    scored.sort(key=lambda x: x[0], reverse=True)
    base = [r for _, r in scored][:50] or pool[:50]


    # 交给蓝心重排（若失败则用规则分）
    try:
        prompt = _build_llm_prompt(prof, base, feedback=feedback)
        content = ask_vivo(prompt, temperature=0.2)
        ids = _safe_parse_ids(content)
        id2res = {r['id']: r for r in base}
        ordered = [id2res[i] for i in ids if i in id2res]
        # 兜底把没被点名的也拼进去
        if len(ordered) < size:
            rest = [r for r in base if r['id'] not in ids]
            ordered.extend(rest)
    except Exception as e:
        ordered = [r for r in base]  # 失败就用规则分

    final = ordered[:size]
    # 记录曝光（推荐也算一次展示）
    if account:
        cur.executemany("""
          INSERT INTO sh_event_log(account_number, resource_id, event_type, event_value)
          VALUES (%s,%s,'click',0)
        """, [(account, r['id']) for r in final])

        mysql.connection.commit()

    def _diversify(items, key='subject', k=2):
        seen = defaultdict(int);
        out = []
        for it in items:
            v = it.get(key)
            if seen[v] < k:
                out.append(it);
                seen[v] += 1
        return out + [it for it in items if it not in out]

    # 重排后：
    ordered = _diversify(ordered, key='subject', k=3)
    # 新增：先过滤掉 exclude，再回填
    if exclude_ids:
        ordered = [r for r in ordered if r['id'] not in exclude_ids]
    if len(ordered) < size:
        # 从 pool 里按现有排序顺序补齐（不在 exclude 且不重复）
        used = {r['id'] for r in ordered} | exclude_ids
        backfill = [r for r in base if r['id'] not in used]  # 用 base 或 pool 都行
        ordered.extend(backfill[:size - len(ordered)])

        # === 最终再做一次严格去重，杜绝同批重复 ===
        seen = set()
        deduped = []
        for r in ordered:
            if r['id'] in seen:
                continue
            seen.add(r['id'])
            deduped.append(r)

    final = [_fix_cover_url(dict(r)) for r in ordered[:size]]



    return jsonify({"resources": final})



def _recent_events(cur, account, hours=720, limit=1000):
    """取近 N 小时用户行为（点击/点赞/收藏/曝光），越近权重越大"""
    if not account:
        return []
    cur.execute("""
      SELECT e.resource_id, e.event_type, e.event_value, e.created_at,
             r.subject, r.grade, r.tags, r.title
      FROM sh_event_log e
      JOIN sh_resource r ON r.id = e.resource_id
      WHERE e.account_number=%s
        AND e.created_at >= DATE_SUB(NOW(), INTERVAL %s HOUR)
      ORDER BY e.created_at DESC
      LIMIT %s
    """, (account, hours, limit))
    return list(cur.fetchall())

def _build_feedback_profile(events):
    """
    依据事件构造偏好画像：
      - subject / grade 偏好分
      - 热门 tags
      - 最近正反馈的标题（做 few-shot）
    用时间衰减：权重 = base * exp(-Δt/τ)，τ 取 10~14 天比较稳。
    """
    sub_score = defaultdict(float)
    grade_score = defaultdict(float)
    tag_score = defaultdict(float)
    pos_titles = []

    now = datetime.datetime.utcnow()
    tau_days = 12.0  # 衰减时间常数（可调）

    # 事件权重基准
    base = {'click': 0.5, 'favorite': 3.0, 'unfavorite': -2.0,
            'like': 2.0, 'unlike': -1.5, 'expose': 0.1}

    for ev in events:
        et = ev['event_type']
        w0 = base.get(et, 0.0)
        if w0 == 0:
            continue

        # 计算时间权重
        try:
            dt = (now - ev['created_at']).total_seconds() / 86400.0
        except Exception:
            dt = 0.0
        w = w0 * exp(-dt / tau_days)

        # 累积分数
        if ev.get('subject'):
            sub_score[ev['subject']] += w
        if ev.get('grade'):
            grade_score[ev['grade']] += w

        # tags 是 JSON；可能为 None
        tags = ev.get('tags')
        if isinstance(tags, (bytes, str)):
            try:
                tags = json.loads(tags)
            except Exception:
                tags = None
        if isinstance(tags, list):
            for t in tags[:8]:
                tag_score[t] += w * 0.8

        # 收集最近的“正反馈”标题做 few-shot
        if et in ('like','favorite') and ev.get('title'):
            if len(pos_titles) < 8:
                pos_titles.append(ev['title'])

    # 取 Top-N 偏好
    def topn(d, n=5):
        return [k for k,_ in sorted(d.items(), key=lambda x: x[1], reverse=True)[:n]]

    return {
        'top_subjects': topn(sub_score, 5),
        'top_grades':   topn(grade_score, 5),
        'top_tags':     topn(tag_score, 8),
        'fewshot_titles': pos_titles
    }




