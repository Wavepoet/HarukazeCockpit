# ==============================================================================
# HarukazeCockpit - OpenBao 凭据金库服务配置 (bao.hcl)
# 使用持久化本地文件存储后端 (file storage)
# ==============================================================================

ui = true

storage "file" {
  path = "/bao/data"
}

listener "tcp" {
  address     = "0.0.0.0:8200"
  tls_disable = 1
}

api_addr = "http://127.0.0.1:8200"

default_lease_ttl = "168h"
max_lease_ttl     = "720h"
