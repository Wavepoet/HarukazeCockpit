# ==============================================================================
# hzrukazeCockpit - OpenBao 凭据金库服务配置 (bao.hcl)
# ==============================================================================

ui = true
disable_mlock = true

storage "file" {
  path = "/bao/data"
}

listener "tcp" {
  address     = "0.0.0.0:8200"
  tls_disable = 1
}

default_lease_ttl = "168h"
max_lease_ttl     = "720h"
