# 工业物联网跨域访问控制实验

这是教学原型。单台计算机上运行两个独立的验证进程和一个协调进程，使用 Python 及 Ed25519。没有调用外部链，也没有工厂生产数据。脚本只在本地创建自己的输出目录。第一次安装依赖需要从包管理服务取得软件包。

## Windows 快速复核

解压完整目录。在包含本文件的文件夹中打开 PowerShell，使用带 pip 的 Python 3.12。以下命令不要求激活虚拟环境。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe verify.py
.\.venv\Scripts\python.exe experiment.py trial
.\.venv\Scripts\python.exe verify.py trial
.\.venv\Scripts\python.exe interleaving.py retry01
```

如系统使用 python 命令，请将首行 py -3.12 换成 python。Linux 或 macOS 采用 python3.12 -m venv .venv，再使用 .venv/bin/python 代替上述虚拟环境解释器路径。建议在短路径解压。保持 fixture.txt 原始换行符，改变换行符会改变 56 字节文件的长度与签名核对中使用的文件摘要。

主实验和交叉实验使用不同目录，传入未使用的目录名。省略目录名时程序自动生成新目录。不要直接打开子脚本当作主程序。实验时只依赖 requirements.txt 指定的密码库。系统资源紧张时进程间通信可能超时，建议在空闲机器复跑。

## 文件与输出

- 阅读索引.md 说明复现论文的定位、原文入口和边界。
- policy.py 实现三种属性决策和独立补全判据。输入前七列是工程师资格、指定设备、读动作、原始波形、波形资质、远程、受管。问号表示未提供。程序用字典省略对应键，显式非法值则拒绝。
- chain.py 实现串行协调下的两方背书、区块验证、状态转换和签名回放。每轮重新生成密钥。公钥包含在各轮 public.json，私钥不保存。
- gateway.py 负责签发、一次性挑战、验签、版本比较和读取。fixture.txt 只是一条固定的测试说明。无真实波形或身份数据。
- experiment.py 为主实验，包括穷举、补证核对、权限交接、版本和时延。试验变量为工程规则中的测试值，非采样用户。
- interleaving.py 为单独的补证期间变更实验。每种情形先从当前状态领票，以缺项请求得到 WAIT，再插入事件并补证。此处用顺序测试明确事件边界，没有模拟多线程调度。
- measured 与 rerun 是主实验首轮与复跑。runlog.txt 与 rerunlog.txt 为对应控制台输出。handoff 与 handoff2 是附加交叉实验两轮。
- verify.py 无参数时验证四份归档，包括两个进程的账本副本、签名、判决和跨轮一致性。带主实验目录名时只核对该轮主实验。附加实验会在运行时自行核对每项结果并回放账本。
- figures 包含报告 11 幅图。plots.py 是可选的制图程序，另装 matplotlib 和中英文字体后可运行。第 1—7 幅为原理或流程，第 8—11 幅来自对应 CSV。制图会重新写入 figures 里的图，建议在副本中运行。字体不同可能影响标注间距。

## 阅读数据

1. matrix.csv 每条是一个三值输入。P、D1、D2 分别是三条规则的原始四值结果。paper 由论文合并逻辑产生，all_fields 是缺项先拦截的执行对照，selective 是改进结果，reference 是独立二值业务谓词穷举所有兼容补全后的参考结论。metrics.csv 中 unsafe_permit 统计放行但仍存在拒绝补全的输入，不能理解为实际事故。
2. supplement.csv 的 input 按固定七位顺序编码。建议按文本读取这一列，避免表格软件消除前导零。all_missing 和 needed 是字段数，分别按行加一次。completions 是该行完整赋值的个数。safe_after 与 deny_after 统计补取指定字段后的判定次数。
3. versions.csv 的 expected 表示业务预期。flags、work、identity、both 分别核对当前状态、再加工单版、再加人员版、再加两个版本。permit 表示允许。integration.csv 记录每个集成用例的预期、实际、读取长度、摘要及当时高度。
4. timing.csv 按纳秒记录成功路径。每种模式预热 20 次，保留 200 次。对每组排序，P95 取第 190 个，中位数取第 100 与第 101 个的平均，除以 1000 得到微秒。测量不会逐次一样，实测波动正常。
5. pending.csv 按事件列出补证前后的链高和判决。版本都过期时先报告工单版本。每个目录的 plant.jsonl 与 vendor.jsonl 应相同，不同轮的密钥、签名和区块摘要应不同。
6. SHA256SUMS.txt 是随包文件的完整性清单，适合核对传输中的文件变化。清单没有第三方签章，无法独立证明数据来源。

## 实现边界

服务商、工厂的业务角色由同一测试驱动调用。两个验证进程各持独立的背书私钥，协调者按序提交并被假定诚实。提交过程不包含生产级分布式事务、网络共识和宕机恢复。属性权威由测试程序按用例签名，未接入外部资质库。不可用测试由显式异常触发。所有读取以同一只读测试文件为终点，原型不包含完整的账户管理、多租户服务或真实设备接口。
