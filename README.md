# Virtual Instrument Bench

虚拟仪器与自动化测试台：把一次仪器会话拆成识别、配置、触发、读数、超时恢复、记录回放等行为，每轮只做一小步、每步都能用脚本独立验收；长期给 VNA、示波器、PCIe、802.3ck、802.3dj 专题提供共同的自动化测试基础。

## Tutorials

- [Tutorial 1 · One identity query](tutorial-01-idn/README.md) — 只发送一次 `*IDN?`：正常模式打印固定虚拟仪器标识，静默模式在 1 秒超时后报告超时并退出。两段运行记录就是本篇教程的完整例子。
- [Tutorial 2 · Single configuration-item write confirmation](tutorial-02-conf/README.md) — 在已完成识别的同一虚拟会话中发送一次 `CONF:FREQ 1.000e9`，模拟器保存该值并返回固定确认 `OK`。
- [Tutorial 3 · Single trigger confirmation](tutorial-03-trg/README.md) — 在已完成识别且已配置 1 GHz 的同一虚拟会话中发送一次 `*TRG`，模拟器将 `triggered` 从 `False` 置为 `True`，保持原有频率配置并返回固定确认 `OK`。
- [Tutorial 4 · Single reading](tutorial-04-read/README.md) — 在已完成识别、配置 1 GHz 且已触发的同一虚拟会话中发送一次 `READ?`，模拟器返回固定模拟电压读数 `0.125 V`。
- [Tutorial 5 · Timeout recovery](tutorial-05-timeout-recovery/README.md) — 演示一次 `READ?` 超时、排除一条迟到应答，并在只重试一次后恢复读取。
- [Tutorial 6 · Deterministic record and replay](tutorial-06-record-replay/README.md) — 把四次固定交换（识别、配置、触发、读数）记录为确定性 JSON Lines transcript，再对全新模拟器回放并逐条精确校验应答；篡改任一应答会被检出。
- [Tutorial 7 · Error queue](tutorial-07-error-queue/README.md) — 发送一次未定义命令 `CONF:BOGUS 1` 入队一条模拟错误，再用两次 `SYST:ERR?` 依次读出 `-113,"Undefined header"` 与 `0,"No error"`，证明队列已读空且会话状态不变。
- [Tutorial 8 · Clear status](tutorial-08-clear-status/README.md) — 发送一次未定义命令 `CONF:BOGUS 1` 入队一条模拟错误，再用 `*CLS` 清掉它并以 `SYST:ERR?` 回 `0,"No error"` 验证；会话配置与触发状态不变，证明 `*CLS` 不是 `*RST`、也不做传输重同步。
