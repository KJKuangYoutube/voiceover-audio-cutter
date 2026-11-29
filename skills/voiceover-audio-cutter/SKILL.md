---
name: voiceover-audio-cutter
description: 口播无损智能剪辑与字幕标记工作流（Mac Apple Silicon 专属优化版）。通过字级语音转写（MLX-Whisper）、达芬奇 Fairlight 级声学分贝扫描与过渡缓冲、中英文术语热词引导、Markdown 划线文本交互，配合 15ms 等功率交叉淡化算法，彻底解决音频拼接电音杂音与爆音问题，实现比肩甚至超越 DaVinci Resolve 的全自动/半自动纯音频口播修剪。
---

# 口播无损剪辑与文本标记修剪引擎 (Voiceover Audio Cutter)

专为 Mac Apple Silicon (M1/M2/M3/M4) 架构深度优化的**纯个人原声音频**智能剪辑方案。
沉淀自真实口播工程实测，彻底解决“电音/杂音污染”、“切除生硬突兀”、“中英文专有名词错漏”以及“macOS 脚本卡死转圈”等核心痛点。

> [!NOTE]
> **设计哲学与技术边界**：
> 本工作流**完全专注创作者个人真实声音的高保真治理**，主动摒弃重型 RVC 变音（吃内存、发热大、缺乏原声灵魂）与生硬 TTS 合成。
> 坚守“**真人原声录制 + AI 极速气口废话修剪 + 广播级平滑缝合**”的黄金生产力路线。

---

## 一、 核心架构与资产规范（三文件管理法则）

剪辑过程中，系统在音频同目录下自动维护三份文件，互不干扰且资产完整：

| 文件名称 | 作用 | 格式说明 |
| :--- | :--- | :--- |
| **`xxx_original.srt`** | **原始对照底稿** | 纯净标准 SRT 格式，记录原录音全部未删减台词与时间戳。**永久保留，绝不修改**。 |
| **`transcript.md`** | **手术剪辑草稿** | 供用户在 VS Code 里阅读。选中废话按 **Option + S** 划删除线（或直接退格删字）。 |
| **`xxx_clean.srt`** | **成片最终字幕** | 剪辑完成后，程序**根据裁切后的新时长毫秒级自动重新校准时间轴**！剔除所有被删词句，直接拖入播放器或工程软件严丝合缝。 |

---

## 二、 达芬奇（Fairlight）声学分贝与过渡平滑算法

在 DaVinci Resolve 中，剪辑干净且不生硬的核心不是粗暴切静音，而是**声学分贝物理检测**与**呼吸过渡缓冲（Pre/Post-roll）**的双重配合：

### 1. 达芬奇核心参数双模调优指南

所有参数均可直接在 `transcript.md` 顶部第一行实时修改，剪辑引擎动态读取：

#### 模式 A：高保真长视频 / 深度口播（推荐！保留自然气口，仅修剪超长停顿）
```markdown
<!-- 达芬奇 Fairlight 声学核心参数调优 (直接在此修改数值) -->
<!-- SILENCE_DB: -40.0 (低于此分贝切除，底噪通常为 -60dB，人声 -35dB) -->
<!-- PRE_ROLL: 0.12 (句首呼吸保留 120ms，进气声与字头爆破音100%完整) -->
<!-- POST_ROLL: 0.12 (句尾衰减保留 120ms，保持自然声学尾韵与环境底噪) -->
<!-- MIN_PAUSE: 0.65 (切记设为 0.65~0.70s，绝不破坏 0.3~0.5s 的正常语感停顿，仅修剪长停顿) -->
<!-- COMPRESS_GAP: 0.20 (长停顿压缩后的呼吸留白 200ms，加前后缓冲形成 440ms 黄金间隙) -->
```

#### 模式 B：紧凑快节奏 / 短视频（适合快问快答、高信息密度）
```markdown
<!-- 达芬奇 Fairlight 声学核心参数调优 (直接在此修改数值) -->
<!-- SILENCE_DB: -38.0 (激进切除轻微环境底噪) -->
<!-- PRE_ROLL: 0.10 (句首保留 100ms) -->
<!-- POST_ROLL: 0.12 (句尾保留 120ms) -->
<!-- MIN_PAUSE: 0.40 (超过 0.4s 的停顿均会被压缩) -->
<!-- COMPRESS_GAP: 0.15 (压缩到 150ms 紧凑呼吸间隙) -->
```

### 2. 彻底消灭电音/爆音：15ms 等功率交叉淡化 (Equal-Power Crossfade)
声音硬切（Hard Cut）会导致振幅在非零交叉点瞬间突变产生电火花般的数字爆音（Clicks & Pops）。
剪辑引擎在每一次拼接处应用 15ms（约 720 个采样点 @ 48kHz）等功率曲线过渡：
- 前段淡出：$f_{out}(t) = \cos(t \cdot \frac{\pi}{2})$
- 后段淡入：$f_{in}(t) = \sin(t \cdot \frac{\pi}{2})$
- 叠加能量保持常数 1.0，波形相位连续平滑，听感与达芬奇完全一致。

---

## 三、 中英文夹杂与科技术语专项校准（Initial Prompt）

口播常涉及客户端 App 名称（如 Clash, Shadowrocket, Surge, Sing-box）或 AI/科技术语（API, LLM, GPT, UI）。
原版 Whisper 容易将英文强行音译为中文字。在 `transcribe_md.py` 中内置专项热词引导词表：

```python
DEFAULT_HOTWORDS = (
    "这是一个科技与软件口播节目，涉及专有名词、App名称和AI术语："
    "Clash, Shadowrocket, Quantumult X, Loon, Surge, Sing-box, Stash, v2ray, Xray, Hysteria, "
    "Claude, ChatGPT, OpenAI, Gemini, DeepSeek, Cursor, VS Code, Python, macOS, iOS, Android, "
    "LLM, Agent, API, UI, App, Token, Web, URL, GitHub, Proxy, Node, SSR, Sub."
)
```
传入 `initial_prompt` 后，模型会优先匹配正确的专有名词大小写与英文缩写。

---

## 四、 纯离线本地模型锁定（杜绝联网与重复下载）

为了防止 HuggingFace 每次运行连网检查远程仓库版本或触发重新下载，执行以下锁定规范：
1. **离线环境变量**：脚本开头强制注入：
   ```python
   os.environ["HF_HUB_OFFLINE"] = "1"
   os.environ["TRANSFORMERS_OFFLINE"] = "1"
   ```
2. **固定本地缓存路径**：将已下载好的 481MB 模型缓存至本地目录：
   `~/.cache/voiceover-cutter/models/whisper-small-mlx`（或通过 `VOICE_CUTTER_MODEL_DIR` 环境变量指定）
   代码直接传递该路径，实现 0 毫秒秒读模型，M1 GPU 7秒极速转录。

---

## 五、 AI 字幕专有名词与技术术语批量纠偏工作流

### 痛点实测：
语音识别模型在处理口语发音时，极易产生同音替代错别字。如果直接在字幕中呈现，会严重影响视频的专业度。

### 标准纠偏字典库（自动对照博客/知识库清洗）：
- **核心术语**：`代理扣断 / 代理科物端` ➔ `代理客户端`，`微偏` ➔ `VPN`，`重行到拉` ➔ `从夯到拉`，`捍协` ➔ `夯`
- **网络技术**：`成绩IP` ➔ `纯净 IP`，`电视代理 / 念试代理` ➔ `链式代理`，`DNS线路` ➔ `DNS 泄露`
- **软件品牌**：
  - `Kalin / Karlin` ➔ `Karing`
  - `Symbols / SynBoss` ➔ `Sing-box`
  - `Headfire` ➔ `Hiddify`
  - `SpiteVPN` ➔ `Spectre VPN`
  - `Charlie` ➔ `Xray`
  - `Mehomo / Clarus` ➔ `Mihomo / Clash`
  - `CrashWorld` ➔ `Clash Verge`
  - `FullCrash` ➔ `Flclash`
  - `CrashParty` ➔ `Clash Party`
  - `Viturion / VituraNG` ➔ `v2rayN / v2rayNG`
  - `ShortdownShars` ➔ `Shadowsocks`
  - `Welgard` ➔ `WireGuard`
- **操作原则**：**时间轴（毫秒数）绝对锁定不动**，仅针对匹配到的错别字文本做drop-in精确替换。

---

## 六、 剪辑后成片字幕等比例变速重排（Time Scale Realignment）

### 场景说明：
创作者在剪辑软件（Final Cut Pro、剪映、Premiere、ScreenFlow）中，经常会对剪辑后的口播音频进行适当加速（如 1.15x 或 1.20x 匀速加速）。
加速后，原有的 `_clean.srt` 字幕时间戳会随之脱节。

### 自动化工具：`scale_srt.py` / `voice-scale`
安装完成后，工具已全局注册为命令行工具（`voice-transcribe`、`voice-cut`、`voice-mix`、`voice-scale`），支持两种调用方式：

1. **指定倍速缩放**：
   ```bash
   voice-scale <字幕.srt> --speed 1.20 -o <加速后字幕.srt>
   ```
2. **两音频自动测速对齐**：
   ```bash
   voice-scale <字幕.srt> --orig-audio <原clean.m4a> --new-audio <加速后未命名项目.m4a> -o <输出.srt>
   ```
程序自动读取音频精确至毫秒的采样时长，计算比值：$t_{\text{new}} = t_{\text{old}} / \text{speed}$，全量重写 SRT，毫秒级严丝合缝对齐。

---

## 七、 创作者专属口播提词与注音心法

### 1. 英文生僻词的汉字近音谐音注音法
当口播稿中包含大量英文软件名称时，强制读英文会导致创作者“脑内多线程打结”，产生大量无意义语气词（*“然后”、“就是”、“这个”*）。
**实战解决方案**：在提词稿中，直接将英文词替换为加粗汉字近音谐音：
- `Shadowrocket` ➔ **【小火箭】**
- `Surge` ➔ **【色儿居】**
- `Clash Verge Rev` ➔ **【克拉雪·弗尔居】**
- `Flclash` ➔ **【福禄·克拉雪】**
- `WireGuard` ➔ **【歪尔嘎得】**
- `Hiddify` ➔ **【希迪发艾】**
- `Karing` ➔ **【卡令】**
- `Potatso` ➔ **【土豆】**
- `Quantumult X` ➔ **【圈 X】**
- `Throne` ➔ **【王座】**

### 2. 幻灯片动效与口播节奏的卡点闭环
在录制天梯榜或多软件盘点时，口播结构严格配合 PPT 动效进行：
```mermaid
flowchart TD
    A["同屏集体亮相 (如6款付费软件同屏展示)"] --> B["单挑鹤立鸡群 (如小火箭单挑，单独入榜【夯】)"]
    B --> C["评述剩余软件 (说明 Surge 太贵、其余用得少等共同理由)"]
    C --> D["批量归类入榜 (剩余 5 款同时落入【NPC】)"]
```
这样既让观众视觉上爽快利落，又避免创作者连续对同构句式产生舌头疲劳。

---

## 八、 快捷键与编辑技巧

在 VS Code `keybindings.json` 中配置了全局删除线绑定：
- **快捷键**：**`Option + S`**（选中文本后按一下，瞬间在两头添加 `~~删除线~~`）。
- **双模式支持**：
  - 模式 1：`~~划线删除~~`。
  - 模式 2：直接退格 Backspace 删字（底层自带 `difflib` 字符级动态对比，自动识别缺失内容并裁切）。

---

## 九、 创作者原生口播录制与前处理规范

为了确保剪辑后音质达到广播级水准，遵循以下录制前置规范：
1. **纯干声录制（Dry Vocal）**：
   - 口播录音时**绝不混入背景音乐（BGM）**，任何带有 BGM 的切片都会导致背景音乐拍子断裂与跳跃。
   - BGM 应在最终生成 `_clean.wav` / `_clean.m4a` 之后，在剪辑软件中作为独立底轨铺设。
2. **防喷麦与电平控制**：
   - 麦克风斜对嘴角 45 度、距离 10~15cm，配合防喷罩。
   - 录音输入电平峰值控制在 `-6 dB ~ -12 dBFS`，为后续 DSP 处理保留充足动态余量（Headroom）。
3. **输出格式推荐**：
   - 原片录音推荐使用高质量 **M4A (AAC 256k/320k)** 或 **24-bit 48kHz WAV**，保证高频泛音与齿音细节完整保留。

---

## 十、 音频工作台打通与 BGM 广播级混音规范（creator-audio-hub 联动）

### 1. 本地免版权音频资产根目录
系统直接打通 `~/Music/00_视频音频工作台/🎵 01_YouTube免版权背景音乐/`：
- **`01_节奏动感与律动卡点/`**：`Forever`, `Like That`, `The Truth`, `Let It Ride` (Anno Domini Beats 原厂高品质节奏乐，极度适合科技评测与天梯榜快速盘点)
- **`02_轻松欢快日常Vlog/`**：`Crazy`, `Dude`, `Crock Pot`, `Pluck It Up`, `Oh My` (轻快吉他/流行，适合开箱、闲聊与功能演示)
- **`03_氛围舒缓治愈与思考/`**：`Never Coming Down`, `Lost Myself`, `Rains Of Meghalaya`, `Through The Night` (深沉电钢琴/环境流，适合观点输出与技术深度总结)

### 2. 人声与 BGM 黄金声学平衡规范（达芬奇广播级标准）
在专业混音中，口播最忌讳“BGM太响盖住字音”或“BGM太轻听了个寂寞”：

| 声轨维度 | 最佳声学标准值 | 核心处理逻辑 |
| :--- | :--- | :--- |
| **人声主轨 (Vocal)** | **`-14 ~ -16 LUFS`** (峰值 `-3.0 dBFS`) | 人声作为绝对主角，保持清晰明亮、动态稳定、咬字穿透力充足。 |
| **BGM 相对电平** | **`-24.0 dB ~ -26.0 dBFS`** (默认 `-25.0 dB`) | 经过大量工程实测，BGM 低于人声 24~26dB 时，既有明显伴奏律动，又 100% 保证每个字听得清清楚楚。 |
| **次低频切除 (Low Cut)** | **`80 Hz 高通` (highpass=f=80)** | 彻底砍除 80Hz 以下无用低频混浊能量，消灭轰头感与低音共振。 |
| **人声频段避让 (Carving)** | **`2.5 kHz 凹陷 -2.5dB` (Q=1.5)** | 人声存在感与辅音辨识度集中在 2k~4kHz，在 BGM 上温和下切 2.5dB，给人声腾出专属通道。 |
| **高频滚降 (High Rolloff)** | **`12 kHz 低通` (lowpass=f=12000)** | 压制尖锐的高频镲片泛音与刺耳毛刺，保持听感温润舒适。 |
| **平滑淡化包络 (Envelope)** | **头 1.5s 淡入 + 尾 3.0s 淡出** | 音频开头避免突兀切入，结尾人声结束前 3 秒自然淡出收尾。 |

### 3. 一键混音自动化工具：`voice-mix`
通过全局命令 `voice-mix` 调用：

```bash
# 1. 随时查看工作台全部 13 首 BGM 库
voice-mix --list

# 2. 一键智能混音（自动循环 BGM、自动对齐总长、自动频段雕刻与淡入淡出）
voice-mix <人声音频.m4a> --bgm "Forever"

# 3. 自定义 BGM 衰减分贝与输出路径
voice-mix 未命名项目.m4a --bgm "Like That" -v -26.0 -o 最终成片混音.m4a
```

---

## 十一、 创作者三阶分层制作法与终极关键词音效设计（Three-Stage Pipeline）

严禁在第一步“一锅炖”。必须严格恪守**分层解耦、由骨到肉**的三阶工业化制作流：

```mermaid
flowchart LR
    Stage1["阶段一：纯干声外科手术<br>(voice-cut)"] --> Stage2["阶段二：台词与时间轴校准<br>(AI纠偏 + voice-scale)"]
    Stage2 --> Stage3["阶段三：关键词音效与BGM设计<br>(音效卡点 + voice-mix)"]
```

### 阶段一：纯干声外科手术（Dialogue Pass - 纯净声学底子）
- **职责**：只对录音原声进行声学分贝检测、长气口压缩与 15ms 平滑缝合。
- **铁律**：**绝对不加任何配乐与音效**！保留绝对干净的纯干声 `_clean.m4a`，为后续换歌、切除单句或加速提供 100% 自由度。

### 阶段二：台词文本与字幕时间轴精校（Subtitle & Timing Pass - 毫秒级基准）
- **职责**：
  1. AI 对照专业词库清洗错别字与 App 专有名词；
  2. 若在剪辑软件中对口播变速（如 1.2x），使用 `voice-scale` 精确重排字幕；
  3. 创作者最终确认人声咬字与字幕时间轴完全锁定（Lock Timecode）。

### 阶段三：基于终稿字幕的关键词音效与 BGM 智能设计（Sound Design Pass - 灵动视听）
只有当人声与时间轴**彻底定稿**后，才基于字幕中的具体台词触发关键词分析，向时间轴精准投放音效与背景音乐：

| 口播台词特征 / 关键词 | 情绪意图 | 推荐匹配 FCP 原厂音效文件夹与音效 | 视听效果 |
| :--- | :--- | :--- | :--- |
| **“第二组来看”、“切换到电脑端”** | 视线转场 / 话题切断 | `01_转场与划行动作` ➔ **Whoosh / Swish / Accent** | 画面卡片飞入，听觉咻咻划过 |
| **“夯”、“顶级机皇”、“第一名”** | 权威登顶 / 重磅高光 | `02_撞击与打击音效` ➔ **Impact / Heavy Hit / Cymbal** | 伴随卡片重重砸入天梯榜顶格 |
| **“拉完了”、“避坑”、“完全不行”** | 趣味吐槽 / 贬损滑稽 | `02_撞击与打击音效` ➔ **Drop / Thud / Clunk** | 卡片坠落到底部或滑稽重击 |
| **“按月订阅”、“美金”、“买断”** | 价格/付费敏感点 | `03_日常工作与生活物品` ➔ **Cash Register / Coin** | 弹出叮当收银金币声 |
| **“大家注意看这里”、“关键功能”** | 重点视觉聚焦 | `03_日常工作与生活物品` ➔ **Camera Shutter / Stapler** | 相机快门或盖章定音 |
| **全片底部伴奏 (BGM)** | 整体科技律动感 | `🎵 01_YouTube免版权背景音乐` (Forever/Like That) | 避让人声频段，平滑衬底铺满全片 |


