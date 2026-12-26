# cn-proxy-sub

自动生成的中国大陆出口（CN）免费代理 Clash / Mihomo 订阅。

## 订阅地址

- **Gitee（国内直连推荐）**：
  `https://gitee.com/yun-stole-my-drink/cn-proxy-sub/raw/master/clash.yaml`
- GitHub（经 jsDelivr）：
  `https://jsd.onmicrosoft.cn/gh/akil-gif/cn-proxy-sub@main/clash.yaml`
- GitHub Raw：
  `https://raw.githubusercontent.com/akil-gif/cn-proxy-sub/main/clash.yaml`

## 工作原理

- `gen_clash.py`：抓取 proxy.scdn.io（CN HTTP/SOCKS5）、proxifly CN 列表、89IP 等公开免费代理源，逐条 HTTP 实测（`http://myip.ipip.net/`），只保留回显归属地为「中国」且可连通的节点，输出 `clash.yaml`。
- `.github/workflows/update.yml`：GitHub Actions 每 15 分钟自动运行，提交到 GitHub 并强制同步到 Gitee 仓库 `yun-stole-my-drink/cn-proxy-sub`（通过账号 SSH 公钥，Actions secret `GITEE_SSH_KEY`）。

## Clash Verge 使用

1. 订阅 → 新建 → 类型选「远程」
2. 订阅链接粘贴 Gitee 地址 → 保存
3. 在「代理」页选择 `CN-SELECT` 组里的 `CN-xxx` 节点（默认 DIRECT 不走代理；`CN-AUTO` 会自动测速选最快）

## 注意

- 免费公共代理存活时间很短，节点列表每次刷新都会大幅变化。
- 仅用于访问无需登录的公开页面或测试；**不要**通过免费代理登录账号、支付或传输敏感信息；如遇证书不受信任提示请立即停用。
- 仅限合法合规用途。
