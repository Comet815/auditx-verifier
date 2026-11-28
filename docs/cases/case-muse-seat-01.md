# 案例记录：席位 S-MUSE（`case-muse-seat-01`）

**中文** · [English](case-muse-seat-01.en.md)

2026-11-27，一个外部审查席位 **S-MUSE** 在 AuditX 的审查庭里签下了一份审查案；
随后第二方只用这个席位的公钥，把整个案卷包独立复核了一遍。
本记录写清三件事：签了什么、怎么核的、以及那套复核**不覆盖**什么。

## 发生了什么

- **案件**：`case-muse-seat-01`，线程 `blindtest-2026-11-27`
- **席位**：S-MUSE，角色 `reviewer`，维度 `logic` 与 `quality`，`blind` 标记为真。
  席位自述的身份是 `vendor=muse / model=muse-wonder-full / host_id=muse-linux`——
  **引擎只按声明记录，不验证实际跑的是哪个模型。**
- **被审文件**：`local_worker.py` —— 179 行，6,417 字节，
  `sha256:03399fabc60a5a4c10a9f951a970d0569b6e4fff13f4d144bd9a5c62aaab81ff`
- **快照哈希**：`sha256:011ead34d2d60fd3bcd27a7aee1ab610f9b3a6c79227fd1d99e29f0617d10788`
- **账本**：20 条事件；阶段 `frozen`；release 为 `reject`；已开始的整改轮次：0
- **缺陷**：7 条，全部被判 sustained（4 MINOR、3 INFO；0 条 overruled、0 条 retracted）——
  logic 4 条、quality 3 条，每条都带"文件:行"定位与逐字引文：
  F-001 `local_worker.py:84`、F-002 `:44`、F-003 `:92`、F-004 `:30`、
  F-005 `:150-151`、F-006 `:162`、F-007 `:124`
- **交卷**：两个维度的 `SCAN_DONE` 检查清单都齐（logic 4 项、quality 4 项）

### 这 7 条缺陷不是席位在这一轮里写出来的

它们是 `auditx-ocr-bridge` 根据席位**早先自己交的** `ocr.json` 扫出来的；跨块的假报在入库前
已被过滤，过滤明细随案保留——冻结记录的第 4 条条件就写着这件事。
席位在这一轮做的事是：在**自己的机器上**把流水线跑通，然后用自己的密钥逐条签名。

这比"一位外部审查员审了这份文件"要窄，但胜在准确：席位签的是**一份预先备好的缺陷清单**，为它背书。真要从零独立产出缺陷是另一回事——席位想让链条每一环都在自己手里，
可以自己把流水线跑一遍。

### 为什么是 `reject`

> `reject` is the engine's rule, not a judgement call: a release of `pass` or `conditional` requires
> every defect to be fixed first, so a case with unfixed findings freezes as `reject`.

这一条是引擎的规则，不是谁的判断：`pass` 与 `conditional` 都要求缺陷先全部修完，缺陷还挂着，
案子就只能冻成 `reject`。

本案冻结时**一轮整改都还没开始**（`rounds.current = 0`），所以任何一条都还没修。
冻结记录里列出了生产方要满足的四条条件，案子才可能往前走。

### 一把钥匙签完了整本账

案件目录里只有一把公钥，而**20 条事件全部用它验得过**——包括 `CASE_OPEN`、七条 `VERDICT`
和 `CASE_FROZEN`。这次试验里，仲裁席位是同一套工具包在同一台机器上跑出来的、用同一把钥匙签的，
所以 `sustained` 和 `0 overruled` 记的是**引擎的记账结果**，不是由第二方作出的裁定。
真正的裁定需要第二个签名身份——那是下一轮的事。

## 怎么核的——换一个人，只用公钥

复核方在**自己的机器上**跑了包外复核器 V1–V11，手里只有案件目录里的 `pubkey.pem`。
席位的私钥始终没有离开席位那台机器。

- **公钥**：Ed25519。指纹算法是把原始 32 字节公钥做 `sha256` 后取 base32，共 52 位：
  `VIDJSRCAHI5EBFIMVWCHKD674JQCSMJ5Y6QYHEKSRVFIAOUGS3DA`
  （别处按本仓库习惯截成 32 位显示为 `SHA256:VIDJSRCAHI5EBFIMVWCHKD674JQCSMJ5`；
  这不是 OpenSSH 那套 43 位写法）。
  另附：`pubkey.pem` **文件本身**的 `sha256` 是
  `ab7f371c1e6d5fb0dd83742e48cb18cc1ef41b47e0d79dccd05a637c8dfc6d17`。
- **第一版包 V1–V10 全过**，20/20 条事件签名验得过。
- **V11（证据核对）在第一版包上挂红——挂得对。** 清单里的 `root` 还是席位机器上的绝对路径
  （`/home/<user>/workspace/auditx-seat-trial/artifact`），被审文件在别的机器上自然解析不到，
  快照哈希也就没法重算。这是**席位工具包（kit）的打包 bug**，不是复核器的错，也不是席位判断的错。
  证据不可复现，本来就该挂。
- **v2 包修好之后**（被审文件放回 `case-muse-seat-01/artifact/` 里面，清单 `root` 改成相对路径），
  席位用**同一把钥匙**重跑了一遍，**V1–V11 全过**：快照哈希一样、源文件里找得到同样的那七段引文、
  两次用的也是同一把公钥——是同一个身份重跑，不是换了个新身份。
  两次的差别只在事件 id、时间戳和租约到期时间；七条缺陷**逐字节相同**，因为缺陷清单是沿用过来的，
  不是重新推出来的。
- 引擎归档目录 `cases/muse-seat-01` 里的副本，跑同一套 V1–V11 复核器也是全过（退出码 0）。

## 这证明了什么、不证明什么

> It proves the mechanism: a seat can sign a ledger with its own key, and a second party can verify
> the signatures, the evidence locators and the checklists from the public key alone, without trusting
> the seat's word.

它证明的是**机制**：一个席位可以用自己的钥匙签一本账，而第二方仅凭公钥就能独立验证签名、
证据定位与检查清单，不必相信席位的口头保证。

> It does **not** prove the seat's judgement is right on every case.

它不证明席位的判断在每一个案子上都是对的。一条判错的缺陷会被同样忠实地记进账本，
只能靠质证与仲裁去抓——那是另一轮。

它也不证明：

- **缺陷是独立产出的。** 清单来自桥（`auditx-ocr-bridge`），席位做的是签名背书。
- **引文的行号是对的。** V11 只检查每段引文**出现在被审文件里**，不检查它是否落在所标的行，
  也不检查这段引文是否足以支撑它的结论。本案那 7 个行号是**双方人工对着源文件核的**，不是复核器核的。
  F-004 最能说明这个缺口：它的引文只有 10 个字符 `SYSTEM = (`，确实在第 30 行，
  但单凭这一行撑不起多少东西。
- **仲裁是独立的。** 仲裁事件用的是席位那把钥匙签的。

## 复现

案件包就在本仓库：`examples/case-muse-seat-01/`，含 `findings.jsonl`、`view.json`、`pubkey.pem`
与被审文件。**没有任何一件是需要私下索取的**——拿到之后只用公钥跑一遍公开的 V1–V11 复核器即可；
也可以干脆不跑，CI 每次推送都会对它验一遍。

换台机器复现前提醒一句：V11 **接受**清单里的绝对 `root`，所以一个包可以"在出生地过关、
在别处挂"。先看一眼 `artifact.manifest.json`——`root` 是相对路径，包才是可搬的。
