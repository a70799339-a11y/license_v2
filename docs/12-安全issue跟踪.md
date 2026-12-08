# 安全 Issue 跟踪（S1~S9，2026-11-24 安全审计）

> 来源：外部安全审计 license_v2_security_issues.md（核实 8 实 1 部分实）。
> 根因复盘见 docs/11。修复必须伴随 T40+ 攻击者回归断言（防回潮）。
> 状态：🔴 未修 ｜ 🟡 修复中 ｜ ✅ 已修（附提交号）｜ ⏸ 外部依赖

| ID | 严重度 | 问题 | 状态 | 修复要点 | 验收断言 |
|---|---|---|---|---|---|
| S1 | 严重 | 客户端信任服务端下发的公钥，签名可伪造 | ✅ | 客户端内置 PINNED_PUBKEY（v1.2.4），验签忽略响应公钥 | 公钥被换时激活失败 |
| S2 | 严重 | 客户编号可激活/枚举/无限流 | ✅ | 激活限流（IP+指纹 15min/10 次）+编号仅既有指纹可用+新授权码随机 8hex | T40.3/40.4/40.5 |
| S3 | 严重 | group_renew 免付款直接续期 | ✅ | 改创建续期订单（RO-单号/待支付），运营确认后生效 | T12.4/12.5 新语义 |
| S4 | 高 | 不带指纹头跳过指纹校验（14 处） | ✅ | not fingerprint or mismatch 一律 401 | T40.1/40.2 |
| S5 | 高 | /api/settings 对 viewer 泄露明文密钥 | ✅ | admin/operator 角色收紧 + secret/api_key/token 键打码 | T40.6/40.7 |
| S6 | 高 | 默认弱口令 + 登录无限流 | ✅ | 登录限流（账号+IP 15min/10 次 429）+初始口令环境变量（ADMIN_PASSWORD 等） | T40.9 |
| S7 | 中 | 无 TLS | ⏸ | 443+证书+强制跳转（需域名/证书） | nginx 监听 443 |
| S8 | 中 | CORS * + credentials | ✅ | CORS_ORIGINS 白名单化；* 时不带凭证 | 代码审查 |
| S9 | 低 | == 比较 + token 边界半边落地 | ✅ | compare_digest + get_current_user 拒 typ=client | T40.8 |

## 备注
- Gitee Issues API 提交失败（token 缺 Issues 写权限，POST 404 "project or enterprise"）——本表为正式跟踪位；如需 Gitee 同步，给令牌加 issues 权限后可补建。
- S2 残留风险：存量顺序号授权码（LIC-2026-XXXX）仍可被限速枚举，建议运营逐步换发高熵码。
- S7 需要域名/证书到位后实施。

---

# 第二轮复审跟踪（N1~N13，2026-11-25 上午，license_v2_code_review.md）

> 详见当日日志。P0：N1 集团激活码高熵化 / N2 限流键纯 IP / N3 设备状态门禁 / N4 指纹打码 / N5 企微续期双轨。
> N6 viewer 授权码打码、N7 套餐校验、N8 LN2 随机 nonce、N9 CSP、N10 env.file 权限、N11 银行卡掩码、N12 限流字典封顶。
> 回归固化 T41（13 条）。N13 挂账（localStorage token → Cookie+CSRF）。

# 三轮复审跟踪（R1~R5，2026-11-25 上午，license_v2_code_review_v2.md）

> R1 旧 token 心跳复活 → get_client_context 集中门禁；R2 演示数据 SEED_DEMO_DATA 门禁；R3 集团激活码创建即生成；
> R4 限流绕过点（按凭据清计数 + IP 聚合上限）；R5 0 元拒单/部署脚本 sudo 读 env。
> 回归固化 T42（8 条）。

# 四轮复审跟踪（F1/L1/L2，2026-11-25，license_v2_code_review_v3.md）

| ID | 严重度 | 问题 | 状态 | 修复要点 | 验收断言 |
|---|---|---|---|---|---|
| F1 | 中（P0 功能回归） | SEED_DEMO_DATA 关闭时套餐/设置也被跳过，全新生产环境续期付款整体不可用 | ✅ | 基础数据与演示数据分离：ensure_plans/ensure_settings 幂等补齐，两分支都调用（含已部署库补数） | T43.1/T43.1b/T43.2 |
| L1 | 低 | 单 IP 登录失败上限可锁死共用出口 IP 的全部员工 | ✅ | 授信键豁免（IP+账号登录成功过则免 IP 聚合上限，单键 10 次仍拦）+ POST /api/auth/rate-limit/clear 手动解除入口（admin） | T43.3/T43.4/T43.6 |
| L2 | 低 | 限流每请求全量遍历计数字典（最多 1 万键）+ 登录 IP 汇总再扫一遍 | ✅ | 惰性修剪（只清本键/本 IP 桶）+ 全量清扫节流 60s 一次 + IP 聚合独立索引 | T43.5（计数语义不变） |

## 四轮复核确认（v3 报告对前轮的复核）
- R1~R5、原 9（上传魔数校验）均确认修复；顺手项（机器人授权码打码、种子审计日志脱敏）被报告点名表扬。
- 遗留（未修，原因见前）：原 6 存量默认口令轮换（挂账：首次登录强制改密）、原 7 TLS（等域名/证书）、N8 DPAPI、N9 withGlobalTauri、N13 Cookie 化。

# 五轮复审跟踪（G1~G4，2026-11-25，license_v2_code_review_v4.md）

> v4 复核确认 F1/L1/L2 已修复，无中危以上新问题；遗留项同前（原 6/原 7/N8/N9/N13）。

| ID | 严重度 | 问题 | 状态 | 修复要点 | 验收断言 |
|---|---|---|---|---|---|
| G1 | 低 | Plan.hotels 是写入时快照（种子在建店前跑→0，之后永不更新） | ✅ | /api/plans 按 Hotel.plan 实时统计；Plan.hotels 字段废弃仅兼容 | T44.1 |
| G2 | 低 | 手动解除限流无审计，被盗用可无痕绕过限流 | ✅ | 每次调用 write_log（操作人/范围/清除条数）；无筛选全清必须 confirm=true | T44.2/T44.4 |
| G3 | 提示 | 授信标记永不过期，长期运行豁免面变大 | ✅ | _LOGIN_TRUSTED_TTL=30 天，过期视为不可信并清除（无改密接口，改密清除暂无处挂钩） | T43.3（授信语义） |
| G4 | 提示 | 键数超限 FIFO 淘汰可能清掉窗口内活跃计数（限流绕过面） | ✅ | 满额拒新键（fail-closed）+ record 拒收新键，不再淘汰活跃计数；已有键正常计数 | T44.5（白盒 9 断言） |

- v3 建议补测落实：T44.3 授信账号单键爆破仍拦（连错→429）+ 按用户名解除恢复；T44.6 套餐改价后重启不重置（t43_seed 场景 4）。
- 未自动化（记录在案）：L2 全量清扫节流 60s 与 15 分钟窗口自动清零（需时间 mock/长等待，白盒语义已由惰性修剪等价断言覆盖）。

# 六轮复审跟踪（H1/M1/M2/L1~L6/I1~I6，2026-11-26，Coze 独立复审 license-v2-代码审核报告）

> 来源：Coze 独立复审（第六轮），对象 commit 64f4686。核实 15 条全部属实（H1 直连后端实测可利用）。
> 修复策略：立即档+顺手档合并一轮；M2 代码入轮、打包 v1.2.6 独立节奏；其余按下列状态。

| ID | 严重度 | 问题 | 状态 | 修复要点 | 验收断言 |
|---|---|---|---|---|---|
| H1 | 高 | SPA 兜底路径遍历→未认证任意文件读取（直连 8000 实测 200 可读 /etc/*） | ✅ | spa_fallback realpath 包含校验，逃逸一律回落 index.html | T45.1 哨兵探针 |
| M1 | 中 | 心跳 gap 用更新后的 last_active 算恒为 0，「中断恢复」告警死代码 | ✅ | 先留底 prev_active 再更新；_parse_ts 双格式兼容（防无秒存量格式 500） | T45.2（含无秒格式） |
| M2 | 中 | set_server 无校验，token/指纹可被诱导外发 | ✅ | 三层收敛：http(s) 格式校验（拒 user@host 伪装）+非 HTTPS confirm 二次确认+换服清 token/license_code 须重激活（UI 弹窗+reload） | main.rs 单测 2 条 |
| L2 | 低 | 回单 base64 先解码后限长 | ✅ | 先按字符串长度预判（7MB）再解码，双重限长 | T45.3 |
| L3 | 低 | settings 可写下划线前缀内部键 | ✅ | 写入侧拒 _ 开头键（与 GET 隐藏语义对齐） | T45.4 |
| I3 | 提示 | 登录限流键 strip、查询不 strip | ✅ | 两处统一 strip 后口径 | T45.5 |
| I5 | 提示 | 私钥先写后 chmod 有可读窗口 | ✅ | os.open O_CREAT\|O_TRUNC 0o600 直接落盘 + chmod 兜底 | 代码审查 |
| L1 | 低 | 编号 count()+1 竞态 | ⏳ 排期 | 序列表/重试设计后做 | — |
| L4 | 低 | utcnow 混用 | ⏳ 部分采纳 | 「库存 UTC+对客北京」为既定口径不动；新代码禁用 utcnow（datetime.now(timezone.utc)） | — |
| L5 | 低 | hotel_name 弱关联 | ⏳ 随版本 | 需数据迁移 | — |
| L6 | 低 | 日志/告警无分页 | ⏳ 排期 | 推广 /api/hotels/page 模式 | — |
| I1/I2/I4 | 提示 | CI/契约用例/回单查看入口 | ⏳ 随迭代 | — | — |
| I6 | 提示 | 缺安全响应头 | ✅ 已修（T10） | 应用层中间件三拓扑一致下发（XFO/nosniff/CSP）；HSTS 随 TLS 选配段（deploy/nginx-tls.conf），证书到位三步启用 | 2026-11-30 |

- M2 备注：换服清凭证比报告建议更严一档（连 license_code 一起清）——防自动重激活把授权码流向新地址；打包 v1.2.6（三处版本号同源）独立节奏，含真机验收。
- H1 备注：nginx 边缘当前已挡主流编码变体（400），但应用层必须自证——直连/内网横向/换部署形态即裸奔。

# 第 1 期任务进度（license-v2-任务安排-第1期，2026-11-26）

- **P0 T1~T3 ✅**（详见 docs/09 v1.2.6 发布与真机验收记录）：版本 1.2.6 打包交付、双口径回归 231/231、四条验收清单全过、tag v1.2.6
- T3 验收中追加修复：**激活路径绕过 M2 门禁**（activate 直存 server_url 不校验/不 confirm）——六轮 M2 修复面漏掉的写入口，与「加新不审旧/修点不修面」同型；已抽 ensure_transport_allowed 公共门禁 + UI 警示 + Rust 单测固化
- M2 行收口：打包 v1.2.6 已完成（原挂账「打包独立节奏」关闭）
- P1 T4~T7 / P2 T8~T10：待启动

## P1 进度（第 1 期）

| 任务 | 内容 | 状态 | 验收 |
|---|---|---|---|
| T4（P1-1） | L1 编号 count()+1 竞态：设置表计数控位+SELECT FOR UPDATE（alloc_code_seq，populate_existing），三处创建接口（Hotel/License/Group）改造；ensure_code_seqs 启动幂等初始化（只升不降）；ensure_groups 同型 len() 隐患一并修 | ✅ 2026-11-26 | T46 三条：20 线程并发建授权/集团无 500、编号唯一且连续、单线程续接；基线 234/234 |
| T5（P1-2） | hotel_id 强关联迁移 | 进行中 | — |

| T5（P1-2） | hotel_id 强关联：models 加 hotel_id（展示冗余 hotel_name 保留）→ tools/migrate_license_hotel_id.py 幂等迁移（ALTER IF NOT EXISTS+按名回填+零丢失对账）→ 4 处查询切换（find_active_license×2/激活反查/门店详情，存量空位按名兼容过渡）→ 新增改名入口（PATCH name，重名校验+授权/告警/订单展示名同步） | ✅ 2026-11-26 | 动库前备份 backup/license_before_hotelid_20261126.sql；迁移对账 1739/1739 零丢失、幂等复跑回填 0；T47 三条（改名后详情不断链/激活+心跳/续期确认顺延）；基线 237/237 |

| T6（P1-3） | L6 日志/告警分页：/api/logs/page /api/alerts/page /api/llm-logs/page（照抄 /api/hotels/page 双端点模式，page_size 默认 50 上限 200；alerts/page 带筛选+全量 stats）；前端 RiskView/SecurityView 服务端分页+页码，审计日志按钮接线操作日志分页表；顺带修 scan_stale_heartbeats N+1（批量去重替代逐酒店 exists，1w 告警量 1417ms→33ms） | ✅ 2026-11-26 | T48 四条：信封切片上限/stats 对照/列表形态回归/1w+ 压测 logs 10ms alerts 33ms（<500ms）；原列表端点不动零回归；T18 加冷启动重试（LLM 首推超时/拒绝环境抖动，当日两次） |

| T7（P1-4） | I1 CI 流水线：.workflow/ci.yml（Gitee Go，push+PR 触发 main）挂接 ci/run_ci.sh（utcnow 门禁→Rust 单测→临时 postgres→uvicorn→run_tests 直连端口）；ci/check_utcnow.py 内容指纹基线（存量 66 处冻结，基线外新增即失败，正反用例已验）；ci/llm_stub.py Ollama 兼容桩（【单店档案】数据接地转抄，T18 走真实 HTTP 回路）；零 SECRET 进仓（JWT_SECRET 临时生成/签名密钥临时目录/库用临时容器或临时实例）。套件 CI 兼容修复：t43_seed 建库打目标实例（原走本机 socket 建错实例）、T10 自足造数（去 h001 硬编码+演示授权过期/设备满耦合）、T48.4 压测 INSERT to_char→now()（text→timestamp 静默失败曾被 dev 存量掩盖）、sql_exec 支持 TEST_DATABASE_URL 隔离 | ✅ 2026-11-26 | CI 口径 243/243 全绿（含 T49 两条门禁断言固化）；H1 探针走直连端口；待手动一次性：Gitee Go 开通流水线+注册主机组并把 ID 填入 ci.yml 的 hostGroupID |

| T8（P2-1） | I4 回单图片查看：GET /api/renew-orders/{order_no}/proof（admin-only）——realpath 归属校验（文件须在 uploads/renew_proof 内）+ 文件名绑定订单号（{order_no}.bin，防伪造 proof_file 指向他单/他目录）+ Content-Type 按魔数判定（JPEG/PNG/WebP/GIF/BMP，未知不服务）+ nosniff；任何越界/伪造/缺失一律 404 不暴露文件系统细节。附带：backend/uploads/ 加入 .gitignore（真实客户回单图防误提交，双向验证过） | ✅ 2026-11-30 | T50 四条：admin 看图（200+魔数+字节一致）/伪造路径 404/越权文件 404 且还原可看/缺图 404+无单 404+非 admin 403；双口径 247/247 |

| T9（P2-2） | I2 跨语言验签契约：tests/gen_cross_vectors.py（TEST 密钥，与生产 canonical_payload 同源）固化 6 例契约向量（baseline/unicode 中文键+emoji/null_empty/float_common/float_exp 断点/int_big 断点）；license-core check_contract_vectors()（cross_verify --vectors 运维批跑 + cargo test 共用）；docs/10「payload 字段类型契约」章节（允许 字符串/64 位内整数/布尔/空值，**禁止浮点与超大整数**，附两端序列化不一致实证表） | ✅ 2026-11-30 | 两端全过：Python 签发侧 --check（确定性+自验）+ Rust 验签侧 cargo test cross_vectors（ok 必过/mismatch 必拒）；T51 三条固化（确定性/契约 lint/manifest 完整性）；双口径 250/250 |
| T10（P2-3） | I6 安全响应头（TLS 改选配不再等证书）：X-Frame-Options DENY / X-Content-Type-Options nosniff / 管理端基础 CSP（script-src 'self'+frame-ancestors 'none'+object-src 'none'，样式内联+图片 data:/blob: 兼容 Element Plus 与回单预览）走**应用层中间件**（nginx/直连/CI 三拓扑一致）；HSTS 只进 443 TLS 选配段 deploy/nginx-tls.conf（RFC 6797 纯 http 下发会被 UA 忽略，故 80 段不加）——证书到位后按文件顶部三步启用 443+HSTS，未启用系统照走 http | ✅ 2026-11-30 | curl -I 双口径头到位（nginx :80 + 直连 :8000）；UI 45/45（CSP 生效下 U10.5 零 JS 报错，功能不受影响）；T52 三条固化（XFO+nosniff / CSP 指令 / HSTS 契约：http 不发+TLS 段在位） |
| 追修（T9 遗留待议，已批准） | 无模型路径变更类请求漏挂「未执行」footer：盘 `_llm_answer` 全部出口发现 **4/5 个 return 漏挂**（无模型早退/LLM 出错/掩码篡改兜底/清单兜底），仅正常出口带——修点不修面同型；抽公共 `_action_footer`（N7）全出口统一过，指令路径（真执行）不挂防反向谎称 | ✅ 2026-12-02 | T27.4（无模型早退：拉黑请求必须含「未执行」+操作指引、无谎称词）+ T27.5（三件套还原后断言）；冒烟+全量回归 |

## 代码评审（2026-12-03，业务逻辑主线）

详见 `docs/13-代码评审-2026-12-03.md`。结论：激活/心跳/验签/告警/推送/权限/客户端状态机主链路符合业务规则；发现：

- **P0-1** 集团旧续期入口未下线（`POST /api/groups/{id}/renew` 免费直续 + 硬编码 2027-12-31 + 只写 Hotel 不写 License；前端 GroupsView 仍调用）——docs/12 S3「已修」只修了客户端自助轨
- **P0-2** 企微直续只写 Hotel.expire_at 不同步 License.expire_at → 客户端心跳（以 License 为准）仍显示旧到期日
- **P1-3** 线上 systemd 单元缺 `--proxy-headers`（仓库有，部署漂移）→ nginx 后 IP 全 127.0.0.1，登录 IP 限流退化
- **P1-4** Hotel.status 无自动流转（即将到期/已过期 仅 seed 赋值）→ 看板状态失真
- **P2×4** 状态函数 fail-open / 多授权不归档 / 版本 tag+后端版本串 / update_available 比较

修复待确认后执行（建议顺序 P0-2 抽公共续期函数 → P0-1 前端改道+旧端点下线 → P1-3 部署 → P1-4）。

### 修复执行（2026-12-03，评审同日）

| 项 | 修复 | 状态 |
|---|---|---|
| P0-2 | 抽 `apply_renewal`/`sync_license_expire`（client_api.py）双写 Hotel+License；企微直续+订单确认+batch-renew 共用 | ✅ T53.2 |
| P0-1 | `POST /api/groups/{id}/renew` 重写为创建续期订单（不再免费直改期）；前端 GroupsView 按钮改「创建续期订单」 | ✅ T53.1 |
| P1-3 | 重装线上 systemd 单元（含 `--proxy-headers`）+ daemon-reload | ✅ systemctl cat 核验 |
| P1-4 | `derived_hotel_status` 派生状态；list_hotels_page/stats/集团 expiringSoon 全改派生 | ✅ T53.3 + stats 不再恒 0 |
| P2-1 | `license_status` fail-closed（expired） | ✅ |
| P2-2 | `create_license` 归档同店旧生效授权 | ✅ T53.4 |
| P2-3 | 后端 FastAPI version 1.1.0→1.2.6（v1.2.7 起随产品版本同步升 1.2.7） | ✅ |
| P2-4 | `update_available` 语义比较 | ✅ T53.5 |
| 待产品决策 | `/api/hotels/batch-renew` free-renew 语义（已补 License 双写，订单化与否待定） | ⏸ |

## 第五轮审核（产品逻辑）处置记录（2026-12-08）

| 项 | 处置 | 状态 |
|---|---|---|
| 原 6 默认弱口令 | 新增 `POST /api/users/{username}/password`（仅 admin，长度≥8，审计不记明文）；三账号口令已轮换为强口令并写入 `/opt/license/env.file`（600，供全新部署）；`ensure_users` 保留启动告警；测试改为读 `ADMIN_PASSWORD`（默认 admin123，CI/新库零影响） | ✅ 2026-12-08 |
| Q1 重复路由装饰器 | 删除 `group_renew` 上重复的 `@app.post` 一行 | ✅ |
| Q2 安全页死按钮 | 「签发策略」改禁用+说明（内置规则）；「立即吊销」改为跳转「授权管理」页（真实吊销入口），消除误操作认知 | ✅ |
| Q3 utcnow 新旧并存 | 不处理：已有 CI 门禁冻结存量+禁止新增，无实际混用报错点 | ⏸ 挂账 |
| 原 7 默认 HTTP | 不处理：TLS 已按决策做选配（deploy/nginx-tls.conf 三步启用），交付时启用 | ⏸ 部署动作 |
| N8 / N9 剩余 / N13 | 不处理：已挂账，CSP 已缓解 N9/N13 | ⏸ 挂账 |
