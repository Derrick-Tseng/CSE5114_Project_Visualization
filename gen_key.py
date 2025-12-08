from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
import base64

print("正在生成密钥，请稍候...")

# 1. 生成 2048位 RSA 密钥
key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

# 2. 导出私钥 (DER 格式，最适合转 Base64 单行)
private_key_bytes = key.private_bytes(
    encoding=serialization.Encoding.DER,
    format=serialization.PrivateFormat.PKCS8,
    encryption_algorithm=serialization.NoEncryption()
)
# 转成 Base64 单行字符串
env_private_key = base64.b64encode(private_key_bytes).decode('utf-8')

# 3. 导出公钥 (给 Snowflake 用)
public_key_bytes = key.public_key().public_bytes(
    encoding=serialization.Encoding.DER,
    format=serialization.PublicFormat.SubjectPublicKeyInfo
)
snowflake_public_key = base64.b64encode(public_key_bytes).decode('utf-8')

print("\n" + "="*60)
print("👉 步骤 A: 复制下面这一整行到 .env 文件的 SF_PRIVATE_KEY_B64 后面")
print("="*60)
print(env_private_key)
print("\n" + "="*60)
print("👉 步骤 B: 复制下面这句 SQL 去 Snowflake 网页里运行")
print("="*60)
print(f"ALTER USER GIRAFFE SET RSA_PUBLIC_KEY='{snowflake_public_key}';")