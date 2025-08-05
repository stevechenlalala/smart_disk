import os
# 添加邮件发送相关导入
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
import tempfile
from werkzeug.utils import secure_filename
from datetime import datetime

# 邮件配置
SMTP_SERVER = "smtp.126.com"
SMTP_PORT = 465
SMTP_USER = "cl14460678@126.com"  # 替换为你的QQ邮箱
SMTP_PASSWORD = "YFw8ywbxBUWrbtTB"  # 邮箱SMTP授权码
OPERATOR_EMAIL = "1985785172@qq.com"  # 运维人员邮箱


def send_feedback_email(category, description, email, attachments=None):
    """发送反馈邮件到运维邮箱"""
    try:
        # 创建邮件对象
        msg = MIMEMultipart()
        msg['Subject'] = f'智能网盘问题反馈: {category}'
        msg['From'] = SMTP_USER
        msg['To'] = OPERATOR_EMAIL
        msg['Date'] = datetime.now().strftime('%a, %d %b %Y %H:%M:%S %z')

        # 解决Python 3.8中f-string限制问题
        # 使用replace('\n', '<br>')替代在f-string中的直接替换
        description_lines = description.replace('\n', '<br>')

        # 构建邮件正文
        body = f"""
        <h2>智能网盘问题反馈</h2>
        <p><strong>问题类型:</strong> {category}</p>
        <p><strong>问题描述:</strong></p>
        <div style="background-color: #f5f5f5; padding: 10px; border-radius: 5px;">
            {description_lines}
        </div>
        <p><strong>用户邮箱:</strong> {email if email else '未提供'}</p>
        <p><strong>反馈时间:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        <hr>
        <p style="color: #999;">此邮件由系统自动发送，请勿直接回复</p>
        """

        msg.attach(MIMEText(body, 'html', 'utf-8'))

        # 添加附件
        if attachments:
            for file_path in attachments:
                with open(file_path, 'rb') as f:
                    file_data = f.read()
                    file_name = secure_filename(os.path.basename(file_path))

                    attachment = MIMEApplication(
                        file_data,
                        _subtype="octet-stream"
                    )
                    attachment.add_header(
                        'Content-Disposition',
                        'attachment',
                        filename=file_name
                    )
                    msg.attach(attachment)

        # 发送邮件
        with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT) as server:
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(msg)

        return True, "邮件发送成功"

    except smtplib.SMTPException as e:
        return False, f"SMTP错误: {str(e)}"
    except Exception as e:
        return False, f"邮件发送失败: {str(e)}"