# STATE — 已经做到哪一步

最后更新：2026-10-20。**0.2.0：管线可用**——在两条线上实测启动并进世界。

## 结论先行（实测）

| 组合 | 启动 | 进世界 | 证据 |
|---|---|---|---|
| **1.21 + Forge 51.0.33 + OptiFine `1.21 J1_pre9`（官方标 N/A）** | 是 | **是**（`Dev joined the game`，冷缓存 + 全新实例 + 0.2.0 jar 复验过） | `[OptiFine] Forge version: 51.0.33`、`[OptiFine] Disable Forge light pipeline`、161 条 `[OptiFine]`、0 崩溃报告、stderr 0 字节 |
| **1.20.1 + Forge 47.4.23 + OptiFine `1.20.1 I6`（官方声明兼容）** | 是 | 未复现（世界未加载，原因待查） | `Setting user`、`Sound engine started`、112 条 `[OptiFine]`、0 崩溃报告、stderr 0 字节；OptiFine 自己在改 Forge 配置 |

`1.21` 那条就是本工程存在的理由：OptiFine 官方把它标成 **not compatible with Forge**，现在通过 OptiForge 能起、能进世界。

## 管线（每个环节都对应一次实测失败）

1. 用户在 `<game>/optiforge/` 放 OptiFine jar（**不能**放 `mods/`）。
2. `OptifinePatcher` 用 OptiFine 自带的 patcher，以**原版客户端 jar**为基包打全部 440 个补丁类。
3. `SrgRemap`：运行时是官方名时把 SRG 成员名改写成官方名（`1.21` 需要；`1.20.x` 是 no-op）。
4. `CollisionFixer`：删掉 OptiFine 额外加的、与官方名撞名的包装方法，把原方法改名占位。
5. `ForgeAccessTransformers`：重放 Forge 的 AT（成员是 SRG id、方法写成 `name(desc)`、`-f` 去 final），
   否则 Forge 自己的 `ForgeRenderTypes` 会撞私有字段。
6. `CompatFixes`：`ShaderInstance.getOrCreate` 里的 `ResourceLocation.withDefaultNamespace` 改成 `parse`，
   否则 Forge 的 `forge:rendertype_*` 着色器名会被判非法（这就是 1.21 卡住的最后一处）。
7. 自有类 + assets 打成 `mods/optiforge-optifine-classes.jar`（真正的 javafml mod，ASM 生成带 `@Mod` 的标记类）。
8. 打包结果按 `sha256(OptiFine)+sha256(base)` 缓存到 `<game>/optiforge/pack/`。

## 已经做过、并且验证过的

| 项 | 状态 | 证据 |
|---|---|---|
| 仓库骨架（Java 17、无 ForgeGradle、一份源码三条线） | 完成 | `src/main/java` 7 个类 |
| `tools/fetch-deps.ps1` 取 ModLauncher 10.0.9 / ASM 9.9.1 / securejarhandler | 完成 | 下载并解出 class |
| `tools/build.ps1`（javac + jar） | 完成并跑通 | `build/libs/OptiForge-0.1.0.jar`，32 076 字节 |
| `tools/check.ps1`：jar 的模块描述符声明了 `ITransformationService`（正是 Forge 判断的那一步）+ `ServiceLoader` 可加载 | 完成并跑通 | `RESULT : OK - 1 service(s) declared and loadable` |
| `.\gradlew build` | **未验证** | 首次要下载 130 MB 发行包，本次没跑 |
| 兼容表生成（645 行：379 兼容 / 90 N/A / 176 无数据） | 完成 | `data/optifine-forge-matrix.csv` |
| 离线诊断（`Diagnose --jar ... --forge ... --mc ...`） | 完成，8 个原件跑过 | DESIGN §3 的表 |
| Forge 发现机制的源码核对（`ModDirTransformerDiscoverer`，分支 1.21.11 与 26.2） | 完成 | DESIGN §2.1 |
| Forge 1.20.1 + OptiFine `I6` 原生跑通的参照日志 | 已有（本机 rig 的历史运行） | `OptiFineTransformer: Targets: 397`、`joined=1`、无 MD5 失败 |
| 表里的空值与 `Forge N/A` 的语义 | 完成（两处独立佐证） | DESIGN §5 |
| **真机：OptiForge 被真实 Forge 发现并运行**（1.21 + Forge 51.0.33，以及 1.21.1 + Forge 52.1.20） | 完成 | 两次启动日志都有 `[OptiForge] onLoad, alongside [optiforge, mixin, OptiFine, fml]` 与 `optiforge/diagnose.txt` |
| **真机：1.21.1 + Forge 52.1.20 + OptiFine `J1`（声明兼容）STARTED** | 完成 | `Setting user` / `Sound engine started` / 169 条 `[OptiFine]` / 0 崩溃报告 |
| **真机：1.21 + Forge 51.0.33 + OptiFine `J1_pre9`（N/A）的失败点** | 完成 | `NoSuchMethodError: net.minecraft.CrashReport.forThrowable(Throwable, String)` at `Main.main:184` |
| `OptifinePatcher`（离线跑 OptiFine 自己的 patcher） | 完成，10 个构建 × 25 类全部 MD5 匹配 | DESIGN §4.2 |
| 载荷成员命名空间实测：`1.20.x`/`1.21` = SRG；`1.21.1`+ = 官方名 | 完成 | DESIGN §4.2 的表 |
| `data/mappings/1.21-srg-to-official.tsv`（75 196 行） | 完成 | `tools/build-srg-map.ps1` join `joined.tsrg` + `obf-official-1.21.tsrg`；抽查 `m_127521_ → forThrowable`、`f_127499_ → LOGGER` |
| `SrgRemap`（常量池级重命名） | 完成，离线验证 | 对 1.21 `CrashReport`：补丁 MD5 匹配 → 重命名 34 个记号、0 个未映射 → `javap` 里出现 `forThrowable(Throwable, String)` 与 `LOGGER` |
| **接管管线（optiforge/ 里的 jar → 补丁 → 重映射 → Forge AT → 交付）** | 完成，真机跑通 | `[OptiFine] Forge version: 51.0.33`、`Sound engine started`、137 条 `[OptiFine]`、着色器子系统与资源重载都到了 |
| 碰撞处理（SRG 名与 OptiFine 加的官方名包装同名） | 完成 | `ModelPart` 保住 `m_171324_` + `getChild` 两个方法，不再 `Duplicate method name` |
| Forge 访问转换器的重放 | 完成 | 335 条授权，10 个类被放宽；修掉 `RenderStateShard.setupState`、`RenderType.create` 的 `IllegalAccessError` |
| 自有类以 javafml mod 形式交付（生成 `@Mod` + 构造器） | 完成 | 否则 `NoClassDefFoundError: net/optifine/util/MathUtils`（LIBRARY 形态进 PLUGIN 层，看的是未变换的游戏类） |
| 运行时命名空间探测（从 classpath 里的 `CrashReport.class` 判断） | 完成 | 不再依赖版本号猜 SRG/官方名 |

## 没有做过（不要当成已实现）

- `1.20.6`、`1.21.3/4/6/7/8/9/10/11`、`26.1.2`、`26.2` 只有 `1.21.6` 与 `26.1.2` 试过（都失败，见下），其余没试。
- `1.20.1` 的进世界没有复现（启动成功、世界未加载）；`1.21` 的进世界已复现。
- 没有 CI；Gradle 构建仍未验证（javac 构建是验证过的）。

## 本轮新测的两条线：同一类模块可见性失败

| 组合 | 结果 | 关键错误 |
|---|---|---|
| 1.21.6 + Forge 56.0.9 + OptiFine `J6_pre3` | 失败 | `NoClassDefFoundError: net.minecraftforge.eventbus.api.Event`，抛点是 `net.optifine.reflect.Reflector.<clinit>`（我们的 mod 模块） |
| 26.1.2 + Forge 64.1.5 + OptiFine `K1_pre2` | 失败 | `NoClassDefFoundError: net.minecraftforge.client.extensions.IForgeVertexFormat`，抛点是游戏类 `DefaultVertexFormat.<clinit>` |

两条线都是"Forge 的类在交付上下文里不可见"：`1.21.6` 是 OptiFine 自有类所在的 mod 模块读不到 Forge 模块，
`26.1.2` 是 `minecraft` 模块读不到 forge 模块（Forge 56/64 不再像 51 那样把这些读边提前补好）。

另外 26.x 还有两个附带问题：Forge 64 需要 Java 25（本机只有 27，报 `Module.implAddExportsOrOpens` 缺失）；
OptiFine 26.x 的 `Options.loadOfOptions` 在 `optionsof.txt` 缺失时 AIOOBE（从 rig 里复制一份可绕过），
并且它要找 `optifine.OptiFineResourceLocator`——那在 jar 里 `optifine/**` 那一半，我们没有 stage。

### 模块可见性：已试过的两条路（本轮）

1. **反射 `Module.implAddReads`** —— 失败：`InaccessibleObjectException ... java.base does not "opens java.lang"
   to module OptiForge`，即启动器只对 Forge 自己的模块开了这个口子，没对无名模块开。
2. **在游戏模块内注入调用** —— 已实现（`ModuleReadsInjector`：给 `net.minecraft.CrashReport` 生成两个私有静态方法，
   在它的 `<clinit>` 里沿父层链对所有模块 `addReads`）。**注入确实跑了**（标记行
   `[OptiForge] injected module-read installer running` 出现在 1.21.6 的日志里），但 `Event` 仍然
   `ClassNotFoundException`。也就是说动态加读边没能影响 Forge 的 `SecureModuleClassLoader` 的解析，或
   `eventbus` 模块没有把 `net.minecraftforge.eventbus.api` 导出给 `minecraft`。

   下一步的判别实验（很小）：在注入代码里 `println(self.canRead(eventbusModule))` 前后各打一次，并检查
   eventbus 的 `module-info` 是否 `exports net.minecraftforge.eventbus.api`。

3. 该注入默认开启但对已验证线无副作用：1.21 回归跑过——`Setting user`、`Sound engine started`、
   `Dev joined the game`、0 崩溃、161 条 `[OptiFine]`。开关：`-Doptiforge.moduleReads=false`。
### 本轮新增的实测事实（1.21.6 / Forge 56）

- **模块分层**（`-Doptiforge.layerDump=true` 打印）：
  `SERVICE` 91 个模块（含 `net.minecraftforge.eventbus`、`net.minecraftforge.forgespi`、`net.minecraftforge.fmlloader`、
  `org.apache.logging.log4j`…），`PLUGIN` 4 个（`fmlcore`/`javafmlmod`/`lowcodemod`/`mclanguageprovider`），
  `GAME` 4 个（**`minecraft`**、`net.minecraftforge.forge` 等）。我们的 staged mod 在 `PLUGIN`，
  失败点是**它读不到 `SERVICE` 层的 `eventbus`**（`Reflector.<clinit>` 直接引用 `Event`）。
- `ModuleLayer` **没有 `parent()`**，只有 `parents()`（返回 `List`）。之前注入代码里用了 `parent()`，
  `NoSuchMethodError` 被 try/catch 吞掉，所以"注入跑了但没效果"。已改。
- **FML 不接受带 `module-info` 的 mod jar**：`AbstractModProvider` 报
  `Failed to parse ... module-info`，于是整个 staged jar 被丢弃 → 立刻出现
  `NoClassDefFoundError: net/optifine/util/MathUtils`。所以"给 mod jar 加显式模块描述符"这条路是死的
  （已确认不是写法问题）。
- `additionalClassesLocator` 在 Forge 51/56 的 ForgeBootstrap 启动下**从未被调用**（两代日志都没有
  `additionalClassesLocator() requested`）。

#### 突破：1.21.6（N/A）现在能启动（2026-10-20）

两处修复让 `1.21.6 + Forge 56.0.9 + OptiFine J6_pre3` 从"启动即死"变成
**`Setting user` + `Sound engine started` + 250 条 `[OptiFine]` + 0 崩溃报告 + stderr 0 字节**
（OptiFine 自己报 `Forge version: 56.0.9`）。

1. **`OwnRefs`**：把 OptiFine 自有类里对 `net/minecraftforge/**`、`net/neoforged/**` 的**类字面量**
   （`ldc Type`）换成 `Object.class`。1.21.6 的自有类里只有 3 个文件提到 Forge，致命的是
   `net.optifine.reflect.Reflector` 里对 `net.minecraftforge.eventbus.api.Event` 的类字面量——
   模块读边拿不到，就干脆不要硬链接（OptiFine 的 Reflector 本来就"类不存在"当正常情况）。
2. **`ForgeAccessTransformers` 漏了类级 AT**：Forge 的 cfg 里有 `public a.b.C` 这种只有两个 token 的行，
   之前用 `parts.length < 3` 直接跳过，于是 `ModelDiscovery$ModelWrapper` 没被 public 化，
   报 `IllegalAccessError: failed to access class ... from class ModelContext`。
   现在类级授权也会应用（1.21 上 AT 授权数 335 → 392，重放到的类 21 → 39，回归通过）。

1.21 回归：`Dev joined the game`、0 崩溃、161 条 `[OptiFine]`，确认没有副作用。

### 1.21.6 进世界的下一个阻塞

进世界时 `Dev joined the game` 已出现，随后崩溃：

    NoSuchMethodError: 'boolean BlockModelPart.useAmbientOcclusion(BlockState, RenderType)'
      at ModelBlockRenderer.renderModel
      at ModelBlockRenderer.tesselateBlock

我们替换的 `BlockModelPart`（来自 OptiFine 载荷，`extends IForgeBlockModelPart`）只有
`useAmbientOcclusion()`，没有 Forge 那个带 `(BlockState, RenderType)` 的重载——说明该重载是 Forge
**运行时**才加上去的，而我们用 OptiFine 的补丁整类替换后丢掉了它。下一步：要么让 Forge 的补丁再叠加一次
（确认它是不是 Mixin/transformer），要么在 `OwnRefs` 之外加一遍"保留 Forge 后加成员"的处理
（例如从 Forge 的 client jar 里取同名类做成员并集）。
### 0.5.0：七条 1.21.x 线全部实测通过（2026-10-20）

| MC | Forge | OptiFine | 官方 Forge 列 | 启动 | 进世界 |
|---|---|---|---|---|---|
| 1.21 | 51.0.33 | `J1_pre9` | N/A | 是 | 是 |
| 1.21.6 | 56.0.9 | `J6_pre3` | N/A | 是 | 是 |
| 1.21.7 | 57.0.3 | `J6_pre7` | N/A | 是 | 是 |
| 1.21.8 | 58.1.26 | `J6_pre13` | 兼容 | 是 | 是 |
| 1.21.9 | 59.0.5 | `J7_pre2` | N/A | 是 | 是 |
| 1.21.10 | 60.1.18 | `J7_pre9` | 兼容 | 是 | 是 |
| 1.21.11 | 61.2.4 | `J9_pre4` | 兼容 | 是 | 是 |

每条都是 `Setting user` + `Sound engine started` + `Dev joined the game` + 0 崩溃报告 + stderr 0 字节，
OptiFine 自己打印对应的 `Forge version:`。1.21.7/8/9/10/11 都**不需要新增兼容补丁**，说明管线本身是稳的。

rig 经验：NeoForge 21.7 那个 13.6 MB 的世界会在 `Preparing spawn area: 51%` 卡住，换同实例的
`CaptureWorld`（3.8 MB）秒进——卡的是世界不是加载器。
### 26.x：环境就绪，卡在一处接口注入（2026-10-20）

- 已下载 **JDK 25**（`build/jdk25`，Temurin 25.0.4.1）——26.x 必需，JDK 27 上 Forge 64 会因
  `Module.implAddExportsOrOpens` 缺失报错。
- **对照组**：纯 Forge 26.1.2（64.1.5）+ JDK 25 → `Setting user` + `Sound engine started`、0 崩溃，
  说明 rig 本身没问题。
- **带 OptiForge**：仍然
  `NoClassDefFoundError: net/minecraftforge/client/extensions/IForgeVertexFormat`，抛点是游戏类
  `com.mojang.blaze3d.vertex.DefaultVertexFormat.<clinit>`。
  - 我们产出的 `DefaultVertexFormat`（OptiFine 载荷）里**没有任何** Forge 引用（扫过常量池），
    基包 jar（`versions/26.1.2-forge-64.1.5/26.1.2-forge-64.1.5.jar`）里的同名类也**没有**实现该接口
    → 说明这个接口是 Forge 在运行时（Mixin/transformer）后加的。
  - 已实现"并集"（`mergeInPlaceAdditions`：把 transform 入参里多出来的接口/方法/字段并进我们的结果），
    但**入参里也没有**该接口 → 说明它是在我们之后才被加上的，或者由另一种机制（AT+运行时注入）完成。
    并集本身无害：1.21.11 回归仍 `Dev joined the game`、0 崩溃。
- 下一步：在 Forge 64 里定位给 `DefaultVertexFormat` 加 `IForgeVertexFormat` 的那段代码
  （大概率是 forge 的 mixin 配置），确认它在我们之后运行却没生效的原因；或直接由 OptiForge
  按"类名 → 应实现的接口"补上（先只补这一个）。另需照旧补 `optifine/**` 的
  `OptiFineResourceLocator`（26.x 的 Reflector 报 "Class not present"）。
### 本轮发现的两个"验收集成"问题（重要）

1. **实例 `mods/` 里的旧 OptiForge jar 会被一起加载**：每次测试都把新 jar 拷进去，但旧的
   `OptiForge-0.2.0.jar` 一直在，Forge 会把两个都加载，实际跑的是**旧代码**（表现为 pack 目录名一直是
   `v2-…`，而源码已经是 v3）。**从今以后每次启动前清掉除被测 jar 之外的所有 `OptiForge-*.jar`。**
2. **pack 缓存键只看输入 jar 的哈希**，不含"处理逻辑版本"，所以旧缓存会被无限复用——`OwnRefs`、
   类级 AT、`CompatFixes` 这些包构建期的修复在旧缓存上**根本没跑过**。已把
   `PACK_VERSION` 提到 `v3`（改处理逻辑时必须再提）。

这两点意味着：**上一轮 1.21.7 / 1.21.8 / 1.21.9 / 1.21.10 / 1.21.11 的"进世界"需要在干净环境下重验**。
已经用干净环境（单 jar + 新建 v3 pack）重验通过的是：**1.21（51.0.33）**、**1.21.6（56.0.9）**、
**1.21.7（57.0.3）**、**1.21.8（58.1.26）**、**1.21.9（59.0.5）**、**1.21.10（60.1.18）**、**1.21.11（61.2.4）**——
七条线全部是 `Dev joined the game` + 0 崩溃 + stderr 0 字节，pack 目录都是 `v3-…`。
工具：`tools/rig-verify.ps1` 负责"清掉旧 jar、清 pack、跑一次、从日志里抓证据"，避免再被试运行环境误导。

### `mergeInPlaceAdditions` 的坑

为了不丢别的 transformer 已加到类上的接口/成员，transform 现在把入参里多出来的接口/方法/字段并进结果。
第一版把**原版的 `<clinit>`** 也并了进来，而 OptiFine 有时把原版静态字段改成实例字段
（`BreezeWindLayer.TEXTURE_LOCATION`），于是 `IncompatibleClassChangeError: Expected static field`。
现在**跳过 `<clinit>`/`<init>`**，1.21 与 1.21.6 干净环境下均通过。
### 26.1.2 的真实首因（本轮定位）

用 `-Xlog:class+load=info` 跑完后，日志里**第一个**异常不是 `IForgeVertexFormat`，而是：

    java.lang.IllegalArgumentException: wrong number of arguments: 4 expected: 5
      at net.optifine.reflect.Reflector.callLong
      at com.mojang.blaze3d.platform.Window.<init>(Window.java:113)

即 OptiFine 通过反射调 `ImmediateWindowHandler.setupMinecraftWindow`（4 个参数），而 Forge 26 里这个方法
变成了 **5 个参数**。这条只是 OptiFine 记的 WARN；随后 Forge 打 `Preparing crash report`，崩溃报告里的
`NoClassDefFoundError: IForgeVertexFormat` 是**后续**错误，不是首因。

下一步（二选一）：

1. 在 `CompatFixes` 里给 `net.minecraft.client.Minecraft`/`Window` 的 Reflector 调用补上第 5 个参数
   （需要先确认真实签名：`javap` Forge 26 的 `ImmediateWindowHandler`）；
2. 或者让 OptiFine 跳过 `ImmediateWindowHandler` 路径（Forge 26 自己的窗口处理接管），代价是 early-window
   行为可能与 OptiFine 预期不同。

另外 26.x 还缺 `optifine/**`（`OptiFineResourceLocator`）的 staging：日志里 OptiFine 自己报
`(Reflector) Class not present: optifine.OptiFineResourceLocator`。
### 26.x：窗口反射已修，剩下 `IForgeVertexFormat`（本轮）

已实现并生效（`compat fixes: 1`，日志有 `[OptiForge] compat fix in com.mojang.blaze3d.platform.Window:
bypassed ImmediateWindowHandler.setupMinecraftWindow (arity changed on 26.x) x1`）：
在 26.x 上把 OptiFine `Window` 里那个 4 参数的反射调用改成直接返回 `0`，`Window` 会把 0 当作
"没有 early window"，回落到原版窗口创建。之前那条 `wrong number of arguments: 4 expected: 5` 消失。

（顺带修了两处：MC 版本必须在**建包之前**就已知，现在作为参数传进 `prepare()`，不再依赖静态字段；
版本门控的 compat 规则只有 `mcVersion` 以 `26.` 开头时才启用，所以 1.21.x 七条线不受影响。）

**剩下唯一阻塞**：`DefaultVertexFormat.<clinit>(第 9 行)` 触发定义某个类时，
`NoClassDefFoundError: net/minecraftforge/client/extensions/IForgeVertexFormat`（`defineClass1` 处）。
已确认该名字**不在**我们产出的任何 class、`own` 类、基包 jar、26.1.2 profile 的 40 个库里；
需要下一步用 `-Xlog:class+load=info` 找到**正要被定义的那个类**（日志里 `class,load` 的那一行紧挨着报错），
再看它为什么带上这个接口——大概率是 Forge 的 `minecraft` 模块读边问题（`forge` 模块不可读）。
### 26.1.2 现在能到标题界面（本轮）

两处修复叠加后，`26.1.2 + Forge 64.1.5 + OptiFine K1_pre2`（JDK 25）从"窗口创建前就崩"变成：

    Setting user            : 1
    Sound engine started    : 1
    [OptiFine] lines        : 195
    crash reports           : 0

1. **窗口反射**：`Window` 里对 `ImmediateWindowHandler.setupMinecraftWindow` 的 4 参数反射调用改为返回 0，
   回落到原版窗口创建（见上一节）。
2. **摘掉运行时不存在的外部接口**（`ForgeInterfaces`）：OptiFine 26.x 的补丁会让 `VertexFormat`、
   `PoseStack`、`GpuTexture`、`Font`、`GuiGraphics` 等 `implements net.minecraftforge.client.extensions.IForge*`，
   而 Forge 64 的 jar 里**这些接口已经不存在**（1.21.x 的 universal 都还有）。做法：用"本次启动版本的
   jar 集合"建一个类名索引，补丁类里凡是 `net/minecraftforge/**`、`net/neoforged/**` 的接口在索引里找不到就摘掉。
   26.1.2 上摘掉 1 个类（`VertexFormat`），1.21.7 上索引 51952 个类、摘掉 0 个（接口都在，行为不变，回归通过）。

   **注意**：索引必须限定在"本次启动的 Forge 版本"的 jar；一开始用了整个 rig 的 libraries，1.21.x 的 universal
   让索引误报"存在"，结果在 1.21.7 上把真接口摘掉、直接把已验证的线弄坏（已修复并回归）。

**进世界仍未达成**：世界开始加载（`world_gen_settings.dat` 读不到只是 NeoForge 的文件差异），但 200 秒内
没出现 `joined the game`，像是卡在加载/生成阶段。
### 26.1.2 已经能进世界，但进世界后立刻撞 Forge 的 loot 断言（本轮）

用一个**由 Forge 26.1.2 专用服务器生成的世界**（`--installServer` + 首次启动生成）后：

    [OptiFine] Forge version: 64.1.5
    [OptiFine] Disable Forge light pipeline
    Dev joined the game            <-- 进世界成功
    [OptiFine] lines : 203

进世界后 ~0.2 秒，**集成服务器**崩：

    IllegalStateException: Can not retrieve LootModifierManager until resources have loaded once.
      at ForgeInternalHandler.getLootModifierManager
      at ForgeHooks.modifyLoot
      at LootTable.getRandomItems
      at BlockBehaviour.getDrops

**对照**：同一个世界、纯 Forge 26.1.2（无 OptiFine）→ `joined: True`、**0 崩溃**。所以这是 OptiFine
影响资源重载时序导致 Forge 的 `LootModifierManager` 还没初始化就去掉落物。下一步查 OptiFine 26.x 对
资源重载/`ReloadableResourceManager` 的补丁是否吞掉了 Forge 的 reload listener 事件。

rig 经验（有用）：26.x 用 NeoForge 的世界会卡在 `world_gen_settings.dat` 读不到；**用 Forge 自己的
server 生成一个世界**再复制到客户端的 `saves/` 就正常（这条也解释了之前 26.1.2 一直"进不了世界"）。
### 0.6.0：八条线干净通过，1.20.6 一次通过（2026-10-20）

新增 **1.20.6 + Forge 50.2.14 + OptiFine `1.20.6 J1_pre18`**：`joined the game`、141 条 `[OptiFine]`、
0 崩溃、`v3` pack——**不需要任何新修复**。

当前干净通过的组合（都是 `Dev joined the game` + 0 崩溃 + stderr 0 字节）：

| MC | Forge | OptiFine | 官方 Forge 列 |
|---|---|---|---|
| 1.20.6 | 50.2.14 | `J1_pre18` | 兼容 |
| 1.21 | 51.0.33 | `J1_pre9` | N/A |
| 1.21.6 | 56.0.9 | `J6_pre3` | N/A |
| 1.21.7 | 57.0.3 | `J6_pre7` | N/A |
| 1.21.8 | 58.1.26 | `J6_pre13` | 兼容 |
| 1.21.9 | 59.0.5 | `J7_pre2` | N/A |
| 1.21.10 | 60.1.18 | `J7_pre9` | 兼容 |
| 1.21.11 | 61.2.4 | `J9_pre4` | 兼容 |

边界状态：`26.1.2`（N/A）能启动 + 进世界，但进世界后撞 Forge 的 `LootModifierManager` 断言
（纯 Forge 对照不崩）；`1.20.1` 只验证了启动。
### 26.1.2 的 loot 断言：查到的结论（下一轮从这里继续）

- `ForgeEventFactory.onResourceReload(...)` 负责 post `AddReloadListenerEvent`，
  而调用它的 `ReloadableServerResources`（在 Forge 的 client jar 里，二进制补丁过）**不在我们的补丁集**
  ——所以钩子没丢，事件应该照常发。
- 因此这是**时序**问题：quickPlay 进世界时，集成服务器的资源重载还没跑完（OptiFine 的
  ResourcePack/资源加载把它推后了），服务器线程先算掉落物 → `LootModifierManager` 还是 null → 断言。
- 纯 Forge 对照同世界不崩，说明差异确实来自 OptiFine 的资源处理路径。

下一轮候选：
1. 让 OptiFine 的资源重载与 `AddReloadListenerEvent` 的先后关系回到原版（看 OptiFine 26.x 对
   `ReloadableResourceManager.createReload`/`CloseableResourceManager` 的补丁）；
2. 或在 `ForgeInternalHandler.getLootModifierManager` 上做兜底（Forge 的类，我们可以 transform：
   `INSTANCE` 为空时返回一个空的 manager——需要先确认 `LootModifierManager` 能不能无参构造）；
3. 或延迟"进世界"（不可控，跳过）。
### 1.21.1：进世界后 `Direction.getUpdateOrder()` NPE（本轮发现，未修）

`1.21.1 + Forge 52.1.20 + OptiFine J1_pre9`（官方 N/A）能启动、能进世界，但进世界后 ~0.2s：

    NullPointerException: Cannot invoke "java.util.List.iterator()" because the return value of
    "net.minecraft.core.Direction.getUpdateOrder()" is null
      at Level.updateNeighbourForOutputSignal

- 我们产出的 `Direction`（OptiFine 补丁版）里**没有** `getUpdateOrder`；运行时能调到它说明是 Forge 的 Mixin
  补的，但它依赖的静态数据没被初始化——即"整类替换 + 只并成员、不并 `<clinit>`"的后果。
- 试过 `-Doptiforge.skipClasses=net.minecraft.core.Direction`（本轮新增的诊断开关）：能跳过替换，但 OptiFine
  自己的 `RenderEnv` 又需要 OptiFine 给的 AT（`Direction.VALUES` 可访问）→ `IllegalAccessError`。所以不能简单跳过。
- 正确的下一步：合并时**把入参 `<clinit>` 里只初始化"我们缺失字段"的那部分搬过来**（不能整段并，避免二次初始化）。

顺带确认：1.21.1 的基包本来就选的是 `1.21.1-forge-52.1.20.jar`（Forge 的 client jar），不是原版 jar——
`findBaseJar` 现在也显式优先 Forge client jar（对其它线无影响）。
### 26.2 也测了（本轮）：能启动 + 进世界，随后崩；两处尝试已回退

- `26.2 + Forge 65.1.5 + OptiFine K2_pre4`（JDK 25）：`Setting user`、`Sound engine started`、
  192~200 条 `[OptiFine]`、`Dev joined the game`（世界用 Forge 26.2 专用服务器生成）。
- 进世界后客户端崩 `IllegalAccessError: LevelExtractor tried to access private method
  LevelRenderer.weatherEffectRenderer`——Forge 26.2 的 AT 里有收窄行
  `private-f net.minecraft.client.renderer.LevelRenderer weatherEffectRenderer`，我们原样应用后把方法变成 private。
  - 尝试"AT 只放宽不收窄"：26.2 的这个错消失了，但**已验证的 1.21.7 立刻回归**（1 崩溃、进不了世界），
    所以已回退。正确做法是按行/按版本判断哪条收窄是给同包调用者用的，而不是全局策略。
  - 修好 AT 之后 26.2 的下一个错变成 `NoSuchMethodError: Gui.popLayer()`（`Screen.onClose` → `Gui`），
    与我们替换 `Gui` 后丢掉 Forge 运行时补的方法同类。
- 1.21.1 的 `<clinit>` 字段初始化合并也试过：抽取语句时用"行号标签"当边界不成立，
  在 `ResourceLocation.<clinit>` 产生 `VerifyError: Operand stack underflow`，已回退。正确做法需要
  **栈模拟**来确定语句起点。

两处实验都已回退，`tools/build.ps1` / 1.21.7 回归通过（`joined the game`、0 崩溃）。
### 26.x：AT 收窄按版本处理（本轮），`popLayer` 类问题仍在

- AT 重放现在**只在 26.x 上"只放宽不收窄"**（`ForgeAccessTransformers` 的 `widenOnly`，由 `mcVersion`
  决定）。效果：26.2 的 `IllegalAccessError: LevelExtractor -> private LevelRenderer.weatherEffectRenderer`
  消失，崩溃数 2 → 1；1.21.x 行为完全不变（1.21.7 复查 `joined the game`、0 崩溃）。
- 26.2 剩下的错是 `NoSuchMethodError: Gui.popLayer()`（`Screen.onClose` 调用）。查过：**基包 jar 里的
  `Gui` 也没有 `popLayer`**，所以它是 Forge 运行时加给 `Gui` 的方法，而我们整类替换后它没生效——
  和 1.21.1 的 `Direction.getUpdateOrder()` 同一类问题（Mixin 在我们之后注入，注到我们替换的类上不成）。
- 试过让 transformer **投 DEFER**（期望最后运行、能看到 Forge 的注入）：ModLauncher 直接
  `VoteDeadlockException`（`ClassTransformer.performVote`）。该开关 `-Doptiforge.deferVote=true` 保留但默认关闭，
  结论记在这里：这条路不通。

下一步（真解法）：把"整类替换"改成**差异应用**——构建期算出 OptiFine 补丁相对基包的差异，运行时把差异
应用到 Forge 处理过的类上，而不是用我们的整份字节替换；这样 Mixin 的注入天然保留。
### 26.x：父类被补丁改回 Object 的问题修好了（本轮）

- 现象：26.2 进世界后 `NoSuchMethodError: Gui.popLayer()`。查证：Forge 的 client jar 里
  `Gui extends net.minecraftforge.client.gui.overlay.ForgeLayerInstance`（`popLayer` 继承自它），
  而 **OptiFine 的补丁输出把父类写回了 `Object`**（它的 xdelta 以原版为基准）。
- 修法（`OptifineClassTransformer`）：合并时若我方父类是 `Object` 而入参（Forge 处理过）的父类不是，
  **采纳入参的父类**，并把构造器里的 `invokespecial java/lang/Object.<init>()V` 改写成
  `ForgeLayerInstance.<init>(Minecraft)`（`Gui` 构造器第一个参数就是 `Minecraft`）。
  不重写会得到 `VerifyError: Bad <init> method call ... Type java/lang/Object is not assignable to Gui`。
- 结果：**26.2 的 `popLayer` 错误消失**，进世界后剩下的唯一崩溃就是与 26.1.2 相同的
  `LootModifierManager` 时序断言——**两条 26.x 线现在收敛到同一个问题**。
- 回归：1.21.7 这条规则不触发（无 `adopting superclass` 日志），仍 `joined the game`、0 崩溃。
### 0.7.0：26.2（N/A）也干净通过（2026-10-20）

`26.2 + Forge 65.1.5 + OptiFine K2_pre4`（JDK 25）：`Setting user`、`Sound engine started`、
**`Dev joined the game`**、200 条 `[OptiFine]`、**0 崩溃报告**。

这一步靠两个修复：

1. **父类被补丁改回 Object**（上一轮）：`Gui extends ForgeLayerInstance` 被 OptiFine 的补丁写回 `Object`，
   合并时采纳入参父类并重写构造器 `super` 调用。
2. **loot 管理器时序兜底**（本轮，`RuntimePatches`）：26.x 上集成服务器会在资源重载完成前 tick，
   `ForgeHooks.modifyLoot` 调 `ForgeInternalHandler.getLootModifierManager()` 抛断言。
   给这个方法加 `catch (Throwable)` → 返回未修改的掉落物；管理器在时行为不变，不在时掉落物只是不经过
   全局 loot modifier，而不是把世界打死。仅 26.x 启用。

26.1.2 在 loot 兜底后继续往前：现在崩在 `EntityRenderer.submitNameDisplay` 的
`NullPointerException: renderNameplateEvent is null`（Forge 的 `HasResult`/`Result` 事件对象为空），
下一轮就从这里继续。
### 0.8.0：26.1.2 也干净通过（十条第 6 条 N/A）

`26.1.2 + Forge 64.1.5 + OptiFine K1_pre2`（JDK 25）：`joined the game`、218 条 `[OptiFine]`、**0 崩溃**。

它的最后一处是 `EntityRenderer.submitNameDisplay` 的
`NullPointerException: renderNameplateEvent is null`：

- OptiFine 26.1.2 的反射调用 `Reflector.ForgeEventFactoryClient_fireRenderNameTagEvent` **传 6 个参数**，
  而 Forge 64 里的 `ForgeEventFactoryClient.fireRenderNameTagEvent` 只有 **5 个** → 反射器认为"方法存在"
  但调用返回 null → NPE。
- 修法：建包时用 ASM **实测该方法的参数个数**（`ForgeInterfaces.maxParameterCount`），
  26.x 上 `arity < 6` 就把那段 `exists()` 判定改成 false，走原版名牌路径（判定前 `show`/`content` 已经算好）。
  诊断里会打印 `nameplate event arity: 5 (reflector bypassed)`。
- 顺带把 `OwnRefs`（中和外部类字面量）改成**只中和"本次启动的 jar 里不存在"的类**：之前一刀切导致 26.1.2
  的 `ForgeEventFactoryClient` 字面量也被换成 `Object`。Event 这类真正读不到的仍然被中和（eventbus 是独立
  artifact，不在索引里），所以 1.21 的修复不受影响——1.21 回归 `joined the game`、161 条、0 崩溃。

26.2 同版复验：315 条 `[OptiFine]`、0 崩溃。
### 0.9.0：1.21.1 也干净通过（十一路第 7 条 N/A）

`1.21.1 + Forge 52.1.20 + OptiFine J1_pre9`（JDK 21）：`joined the game`、172 条 `[OptiFine]`、**0 崩溃**。

最后两处：

1. **被采纳字段的惰性默认值**：`Direction.getUpdateOrder()` 是从入参（Forge 处理过）并进来的方法，
   它读的静态字段 `UPDATE_ORDER` 由原版 `<clinit>` 初始化，而我们不并 `<clinit>` → 返回 null。
   现在合并时为"被采纳方法读取的被采纳字段"插入 `if (FIELD == null) FIELD = <空容器>;` 守卫
   （数组 → 空数组，`Map` → `HashMap`，`List`/`Collection` → `Collections.emptyList()`）。
2. **清掉 `final`**：那个字段是 `static final`，从别的（非 `<clinit>`）方法写它会
   `IllegalAccessError: Update to static final field ... attempted from a different method`，
   所以加守卫时同时 `& ~ACC_FINAL`。

另外 `tools/rig-verify.ps1` 的"进世界"检测补上了新版本的情况：MC 26 的进服消息走可翻译组件，
日志里是本地化文本（`Dev加入了游戏`），脚本改为同时认 `logged in with entity id`。

回归：1.21.7（`joined the game`、250 条、0 崩溃）、26.2（`logged in with entity id`、0 崩溃、315 条）。

1.20.1 的进世界仍未成功：**`--quickPlaySingleplayer` 在 Forge 47 下不触发**（日志里只有启动完成，
没有任何世界加载动作），属于测试环境限制；该线启动本身已验证。
### 1.20.1 进世界：三种自动方式都试过（环境限制）

`1.20.1 + Forge 47.4.23 + OptiFine I6` 的**启动**一直是通过的（112 条 `[OptiFine]`、0 崩溃、OptiFine 在改
Forge 配置）。进世界在本测试环境里试过三种方式，**都没有触发世界加载**：

1. `--quickPlaySingleplayer=CaptureWorld`：参数确实送到了游戏（日志 args 可见），但 1.20.1 没有任何反应；
2. `--server 127.0.0.1 --port 25566`（配一个 Forge 1.20.1 专用服务器，世界已生成）：客户端不发起连接；
3. `--quickPlayMultiplayer 127.0.0.1:25566`：同样不发起连接。

服务器端 `Done (11.277s)` 正常，说明服务器没问题；是 Forge 47 客户端对这几个参数的支持问题（1.20 之后
这些入口改成了 quickPlay 系列，Forge 47 的 `Main` 补丁似乎没有把它们接上）。**这不是加载器的问题**，
但本环境无法自动验证，记录在此以免误判成"通过了"。
### 最终全量回归（0.9.0 单 jar + 清空 pack，逐条重跑）

| MC | Forge | OptiFine | 官方 Forge 列 | 进世界 | 崩溃 | OptiFine 日志 |
|---|---|---|---|---|---|---|
| 1.20.6 | 50.2.14 | `J1_pre18` | 兼容 | 是 | 0 | 132 |
| 1.21 | 51.0.33 | `J1_pre9` | **N/A** | 是 | 0 | 161 |
| 1.21.1 | 52.1.20 | `J1_pre9` | **N/A** | 是 | 0 | 172 |
| 1.21.6 | 56.0.9 | `J6_pre3` | **N/A** | 是 | 0 | 249 |
| 1.21.7 | 57.0.3 | `J6_pre7` | **N/A** | 是 | 0 | 250 |
| 1.21.8 | 58.1.26 | `J6_pre13` | 兼容 | 是 | 0 | 237 |
| 1.21.9 | 59.0.5 | `J7_pre2` | **N/A** | 是 | 0 | 236 |
| 1.21.10 | 60.1.18 | `J7_pre9` | 兼容 | 是 | 0 | 226 |
| 1.21.11 | 61.2.4 | `J9_pre4` | 兼容 | 是 | 0 | 146 |
| 26.1.2 | 64.1.5 | `K1_pre2` | **N/A** | 是 | 0 | 210 |
| 26.2 | 65.1.5 | `K2_pre4` | **N/A** | 是 | 0 | 199 |

（26.x 需要 JDK 25；进世界用 `logged in with entity id` 判定，因为 26 的进服消息经过了本地化。）

唯一未复现进世界的是 `1.20.1 + Forge 47.4.23`：启动通过（112 条 `[OptiFine]`、0 崩溃），但 Forge 47
客户端不响应 `--quickPlaySingleplayer` / `--server` / `--quickPlayMultiplayer` 三种自动进服方式，
属于本测试环境限制（专用服务器 `Done (11.277s)` 正常）。
### 1.20.2（矩阵里最后一条现代 N/A 线）：本轮现状

- 该线只有 1 个构建：`preview_OptiFine_1.20.2_HD_U_I7_pre1.jar`，官方标 `Forge N/A`；Forge 侧装了 48.0.1，
  世界用 Forge 1.20.2 专用服务器生成。
- rig 最初缺少 Forge 生成的 vanilla 映射 jar（`client-1.20.2-…-srg.jar` 等）：**必须先把原版 1.20.2 的
  jar/json 放进安装器 scratch 的 `versions/1.20.2/`，再跑 `--installClient`**，否则 `--installClient` 不会
  产出它们（这就是 STATE 里那条"安装器不下载原版"的坑的延伸）。补齐后启动能走更远（22 条 `[OptiFine]`）。
- 当前停在：
  `IllegalAccessError: Update to non-static final field net.minecraftforge.client.gui.overlay.ForgeGui.f_291320_
   attempted from a different class (ForgeGui) than the field's declaring class`
  （`ForgeGui.<init>` 来自 `Minecraft.<init>`）。这个类**不在我们的补丁集**里，怀疑是修复 rig 库时引入了
  重复的 ForgeGui 定义（同名类被两个 loader 定义），下一轮先核对 rig 的库是否有重复 jar。
### 1.20.2 的 ForgeGui 错误：定位到"只有 OptiFine 在场才出现"

三组对照（都在同一个 rig、同一个 Forge 1.20.2-48.0.1）：

| 组合 | 结果 |
|---|---|
| 纯 Forge 1.20.2（无 OptiForge、无 OptiFine） | 正常：`Setting user` + `Sound engine started`、0 崩溃 |
| 有 OptiForge、**没有** OptiFine | 正常：`Setting user`、0 崩溃 |
| 有 OptiForge + OptiFine `1.20.2 HD_U_I7_pre1` | `IllegalAccessError: Update to non-static final field ForgeGui.f_291320_ attempted from a different class (ForgeGui)` |
| 同上，且 `-Doptiforge.skipClasses=net.minecraft.client.Minecraft` | 同一个错误 → 与"是否替换 Minecraft"无关 |

已排除：`ForgeGui` **不在**我们的补丁集、我们的 staged mod jar 里**没有** `net/minecraftforge/**` 类、
OptiFine jar 里也没有 `ForgeGui` 的补丁条目（只有 `notch/net/minecraftforge/client/extensions/IForgeGuiGraphics.class`
这种它自带的 stub）。所以这是 **OptiFine 1.20.2 这个构建与 Forge 48 的相互作用**，不是加载器对它做了错误替换。
该线只有这一个构建，若以后有新的 1.20.2 构建可以再试。
### 0.9.1：修两个只在"版本隔离启动器"上暴露的问题

用户用 PCL 的 `versions/1.20.1-Forge_47.4.20/` 实例测试时出现
`VerifyError: Bad invokespecial instruction: interface method reference is in an indirect superinterface`
（`Mob.lambda$jumpInFluid$4` → `IForgeLivingEntity.jumpInFluid`），而同一组合在测试环境正常。

两个原因，都在"库目录定位"上：

1. **`libraries` 在上两级**：PCL 的实例目录是 `.minecraft/versions/<id>`，库在 `.minecraft/libraries`。
   `LaunchPaths` 原来只查 `gameDir/libraries` 和上一级，于是类名索引几乎为空。
2. **空索引导致误删**：索引不全时 `ForgeInterfaces.strip` 把**真实存在**的 Forge 接口当成"运行时没有"
   从补丁类上摘掉（那次摘了 10 个，`Mob` 的 `IForgeLivingEntity` 就在里面）→ `invokespecial` 的
   直接父接口要求不满足 → VerifyError。

修法：`LaunchPaths` / `findBaseJar` 都**向上最多找 4 层**的 `libraries`；另外新增 `SuperInterfaceFixer`
（建包期发现 `invokespecial` 到接口方法却没有声明该接口时补上，作为兜底）；`PACK_VERSION` 提到 `v4`，
让所有旧缓存重建。

实测（用户同实例、Java 22、PCL profile）：`Setting user`、`Sound engine started`、112 条 `[OptiFine]`、
0 崩溃；索引 38351 个类、误删 0 个。回归：1.21.7 仍 `joined the game`、0 崩溃。
### 0.9.2：视频设置界面崩溃（OptiFine 改父类后误并了旧继承链的方法）

用户点"视频设置"时崩：

    VerifyError: Bad invokespecial instruction: current class isn't assignable to reference class.
      at VideoSettingsScreen.m_6050_(DDD)Z @82

原因：OptiFine 的 `VideoSettingsScreen` 被**改父类**成 `net.optifine.gui.GuiScreenOF`，
而运行时合并把原版（父类 `OptionsSubScreen`）的 `mouseClicked`（`m_6050_`）也并了进来——
里面的 `super.mouseClicked(...)` 指向已经不在继承链上的类 → 校验失败。

修法：合并时若**父类不一致**（`hierarchyChanged`），跳过所有含 `super.` 调用（`invokespecial` 到非自身类）
的方法。离线验证：对同一份入参，合并后不再包含 `m_6050_`。
### 0.9.3：OptiFine 文本显示成键名（mod jar 没有 pack.mcmeta）

现象：视频设置里 OptiFine 的条目是键名（`of.options.AO_LEVEL`、`of.options.DYNAMIC_LIGHTS`、
`of.options.shadersTitle`…），原版条目正常。截图确认后看日志，有两处线索：

1. 启动警告界面：`optiforge-optifine-classes.jar failed to load a valid ResourcePackInfo`；
2. 日志：`Missing metadata in pack mod:optiforge_optifine_classes`。

原因：我们 stage 的 jar 只有 `assets/**` 而没有 `pack.mcmeta`，Forge 不把它注册成资源包，于是
OptiFine 的 `Lang.resourcesReloaded()` 读不到 `assets/minecraft/optifine/lang/<locale>.lang`
（OptiFine 的 UI 文本全在这些 `.lang` 里，`zh_cn.lang` 的 672 个键是齐的，所以不是翻译缺条目）。

修法：stage 时写入 `pack.mcmeta`（`pack_format` 按 MC 版本给：1.20.1 → 15 等），`PACK_VERSION` → `v5`。
验证：两条警告都不再出现，`pack v5-…` 正常构建，118 条 `[OptiFine]`、0 崩溃。
### 0.10.0：mod 身份、协议、缺失 OptiFine 时的提示、版本号修正

- **modId 改为 `optiforge`**（原来是 `optiforge_optifine_classes`），`displayName="OptiForge"`，
  mods 列表里就是一个叫 OptiForge 的 mod；描述与 GitHub 仓库一致
  （"OptiFine on Forge, with Forge Mod Loader loaded alongside."）。
- **协议改为 MPL 2.0**（`mods.toml` 的 `license` 字段 + 仓库根目录 `LICENSE`）。
- **没有 OptiFine 时**：创建 `<game>/optiforge/`，写入 `PUT-OPTIFINE-HERE.txt`（中英双语，含下载地址与
  "不要放 mods/" 的说明），同时清掉上一轮遗留的 `mods/optiforge-optifine-classes.jar`；找到 OptiFine 后
  自动删除该提示文件。实测：无 OptiFine → 目录+提示文件出现、游戏按原版 Forge 启动、0 崩溃；
  放回 OptiFine → 提示文件消失、132 条 `[OptiFine]`、0 崩溃。
- **版本号修正**：`Diagnose.VERSION` 原来是硬编码的 `0.1.0`（诊断报告和生成的 mods.toml 都跟着错）。
  现在由构建写入 `optiforge/version.txt`（`build.ps1` 与 Gradle `writeVersion` 两处），运行时读取；
  实测报告与 mods.toml 均为 `0.10.0`。
### 0.11.0：缺 OptiFine 改成游戏内提示（照 OptiFabric 的做法），并给生成 jar 起可读名字

OptiFabric 的做法（`MixinTitleScreen`）：缺 OptiFine 时在标题界面打开一个 ConfirmScreen（红色标题），
带"打开 mods 文件夹 / 帮助"按钮。OptiForge 没有 Mixin，改成等价的实现：

- 服务仍然创建 `<game>/optiforge/`，并**总是**在 `mods/` 里生成 `OptiForge-<版本>-classes.jar`
  （缺 OptiFine 时里面只有提示类，没有 OptiFine 类），mod 列表里始终是一个 **OptiForge**；
- 生成的 mod 构造函数启动一个守护线程，等标题界面出现后弹出 ConfirmScreen：
  `OptiForge 需要 OptiFine`，正文含 `optiforge/` 绝对路径、下载地址、"不要放 mods/"，点 Yes 打开该文件夹；
  拿不到 ConfirmScreen 时退化为系统 toast，再不行只写日志，绝不崩；
- `Notice` 类随生成 jar 一起打包，并用 ASM `ClassRemapper` 重定位到 `optiforge/generated/Notice`
  （只改名字会留下指向旧类的常量池引用，实测 `IllegalAccessError: ... private field`）；
- 移除 `PUT-OPTIFINE-HERE.txt`（用户要求不要文件提示）；旧版本的 `optiforge-optifine-classes.jar`
  启动时自动删除，避免两个模组抢同一个 modId；
- `findOptifineJar` 照 OptiFabric 的挑选方式：优先文件名含 `OptiFine`，其次验证 jar 里确实有
  `net/optifine/` 类，其它 jar 会被忽略并在诊断里记录。

实测（1.20.1 + Forge 47.4.20）：缺 OptiFine → 标题界面弹出提示框、0 崩溃、mods 里只有
`OptiForge-0.11.0-classes.jar`；放回 OptiFine → 提示不再出现、132 条 `[OptiFine]`、0 崩溃。
### 0.11.1：图标（灰黑色 OF）

用户桌面的 `icon.png`（128×128，蓝底白字 OF）改色后用做图标：把蓝色字改成灰黑 (#2B2B2B)，
放在浅灰圆角底板上（#ECECEC，radius 20），缩放时保持字母原始宽高比并居中——这样在 mods 列表的深色
背景上也有对比度。

落地点：
- `src/main/resources/optiforge/optiforge_icon.png`（OptiForge jar 内）+ `docs/icon.png`（README，512）；
- 生成的 jar 根目录写 `optiforge_icon.png`，`mods.toml` 加 `logoFile="optiforge_icon.png"`
  （正常路径与"只有提示"的路径都写）；
- 实测（1.20.1）：Mods 界面显示灰黑 OF 图标，名称 OptiForge、版本 0.11.1、ModId optiforge、License MPL 2.0。
### 0.11.2：图标改成尖角

按反馈把底板的圆角去掉：浅灰 `#ECECEC` **正方形**底板（128×128，无圆角）+ 灰黑 `#2B2B2B` 的 "OF"，
字母按原始宽高比缩放到 92×49 并居中。`docs/icon.png` 同步为 512×512（最近邻放大，保持硬边）。
### 0.12.0：mods.toml 的作者、Credits、链接与依赖

Mods 界面此前只显示名称/版本/ModId/协议，缺作者与链接。现在 `mods.toml` 由 `OptifinePack.modToml()` 统一生成
（正常路径与"只有提示"路径共用一份），包含：

    authors="Kynarain"
    credits="OptiFine by sp614x. OptiFabric (Chocohead) for the Fabric-side approach."
    displayURL="https://github.com/Kynarain/OptiForge"
    issueTrackerURL="https://github.com/Kynarain/OptiForge/issues"
    logoFile="optiforge_icon.png"
    [[dependencies.optiforge]] forge [1,) / minecraft [1.20.1,)

另外：`OptiForge-<版本>.jar` 自身的 MANIFEST 现在有 `Implementation-Title/Version/Vendor`
（`build.ps1` 与 Gradle 两处都写，`mod_authors` 出现在 `gradle.properties`）；README 增加"作者与链接"一节。

实测（1.20.1）：Mods 界面显示 Authors: Kynarain、Credits、可点击的 Homepage、License: MPL 2.0。
### 0.12.1：Credits 精简

`credits` 从"OptiFine by sp614x. OptiFabric (Chocohead) for the Fabric-side approach."缩短为
`"OptiFine by sp614x"`——mods 界面里 Credits 只写真正的上游依赖；OptiFabric 的参考关系保留在 README 的
Credits 一行里。
### 0.13.0：阶段 1 —— 1.17–1.19.4 支持

目标是把 1.17/1.18/1.19 这几代补齐（Java 17、Forge 37–45、ModLauncher 9/10）。实测已通过 5 条线：

| MC | Forge | OptiFine | 官方 Forge 列 | 结果 |
|---|---|---|---|---|
| 1.17.1 | 37.0.103 | `1.17.1 HD_U_H1` | 兼容 | 服务器端 `Dev joined the game`、79 条 `[OptiFine]`、0 崩溃 |
| 1.18.2 | 40.2.9 | `1.18.2 HD_U_H9` | 兼容 | 同上（81 条） |
| 1.19.2 | 43.2.14 | `1.19.2 HD_U_I2` | 兼容 | 同上（80 条） |
| 1.19.3 | 44.0.49 | `1.19.3 HD_U_I2_pre4` | **N/A** | 同上（106 条） |
| 1.19.4 | 45.1.0 | `1.19.4 HD_U_I4` | 兼容 | 同上（104 条） |

改动（四处都在"运行时判定"上，不是补丁逻辑）：

1. **命名空间判定改成按成员名**：原来在 `CrashReport.class` 原始字节里找 `forThrowable`，但 1.19.4 的
   局部变量表里就有这个参数名，于是被判成 official 并错误启用了重映射（用 1.21 的表）。改为用 ASM 读
   类自身的成员：`m_`/`f_` 占多 → SRG，普通名占多 → official。1.17–1.19.4 因此正确判为 **SRG**、
   重映射关闭（这几代的运行时就是"官方类名 + SRG 成员名"）。
2. **JDK 选择按 profile 的 `javaVersion`**：之前按 MC 版本猜，把 1.20.6（Forge 50 需要 Java 21）
   给了 Java 17，启动即 `UnsupportedClassVersionError: class file version 65.0`。现在读
   profile（或 parent）的 `javaVersion.majorVersion`：17 / 21 / 25。
3. **natives 按版本目录**：`launch.ps1` 改成每个版本一个 `natives-<version>` 目录，并从 **classpath 上
   真正解析出的 LWJGL 版本**解压 DLL（1.18.2 的 profile 写 3.2.1，但 classpath 去重后是 3.2.2）。
   原先共用 `natives/` 会 `[LWJGL] Incompatible Java and native library versions` 或
   `Failed to load a library`。
4. **`mods.toml` 的 minecraft 依赖放宽到 `[1.17,)`**：原来 `[1.20.1,)` 直接把 1.19.4 拦在
   "Missing or unsupported mandatory dependencies"。

配套工具：
- `tools/legacy-rig-test.ps1`：自动装 Forge 客户端+服务端、补原版 jar/库/natives、生成世界、
  用 `--server/--port` 连服，输出 `joined / serverSawJoin / crashes / optifineLines`；
- `tools/full-sweep.ps1`：把 12 条 quickPlay 线（1.20.1、1.20.6、1.21–1.21.11、26.1.2、26.2）
  逐条跑一遍并汇总。

本轮全量回归（pack v6）结果：1.20.6、1.21、1.21.1、1.21.6–1.21.11、26.1.2、26.2 共 11 条
`joined=True`、0 崩溃；1.20.1 仍只有启动验证（Forge 47 不响应 quickPlay，也没有 1.17–1.19 那样的
`--server`）。
### 0.14.0：阶段 1 收尾 —— 1.18、1.18.1、1.19、1.19.1、1.19.3 与 1.19.4 的第二个构建

本轮把 1.17–1.19.4 里剩下的线与构建补齐（全部用 `tools/legacy-sweep.ps1` + 专用服务器验证）：

| MC | Forge | OptiFine | 官方 Forge 列 | 结果 |
|---|---|---|---|---|
| 1.18 | 38.0.14 | `1.18 HD_U_H3` | 兼容 | 83 条 `[OptiFine]`、0 崩溃 |
| 1.18.1 | 39.1.0 | `1.18.1 HD_U_H6` | 兼容 | 75 条、0 崩溃 |
| 1.19 | 41.1.0 | `1.19 HD_U_H9` | 兼容 | 80 条、0 崩溃 |
| 1.19.1 | 42.0.9 | `1.19.1 HD_U_H9` | 兼容 | 80 条、0 崩溃 |
| 1.19.3 | 44.1.23 | `1.19.3 HD_U_I3` | 兼容 | 106 条、0 崩溃 |
| 1.19.4 | 45.0.23 | `1.19.4 HD_U_I3` | 兼容 | 104 条、0 崩溃 |

每条的服务器端都有 `Dev joined the game` / `logged in with entity id`。

两个明确不可测的项（均已写进 README）：

- **MC 1.17**：Forge 从未发布该版本（`maven-metadata.xml` 里 1.17 线全部是 `1.17.1-37.x`），无法测；
- **OptiFine `1.17.1 HD_U_G9`（官方 N/A）**：即使走 OptiForge 也不行。它的补丁负载引用了**定稿前**的 MCP/SRG 编号
  （`MemoryReserve.m_320811_()`，而 1.17.1 定稿是 `m_182327_()`），属于映射世代问题而不是打补丁问题。
  已核对：G9 负载 3843 个 SRG token 里 582 个不在定稿映射中，H1 是 0/1067；Forge maven 只有一份 1.17.1 配置
  （`1.17.1-20210706.113038`），所以"两份配置 join 重编号"这条修法缺数据源，暂不做。

工具侧本轮的小修：
- `legacy-rig-test.ps1` 下载加重试，并在镜像返回桩文件时走 optifine.net 的 `adloadx`→`downloadx`；
- Forge 安装器下载先校验 zip（截断的安装器否则会在后面以 `Invalid or corrupt jarfile` 失败）；
- `legacy-sweep.ps1` 改为直接从客户端/服务器的日志取证据（`Write-Host` 不进管道，早先版本因此全部读成 False/-1）。
## 下一步（模块可见性）

1. 既然不能改 mod jar 的模块性，就**改引用**：给 OptiFine 自有类做一遍"非强制引用"处理——把
   `net/minecraftforge/**`、`net/neoforged/**` 的类字面量（`LDC Type`）换成
   `Class.forName` + 捕获异常的形式（OptiFine 的 Reflector 本来就把"类不存在"当正常情况），
   这样 `Reflector.<clinit>` 不会因为读不到 `Event` 而失败。
2. 或者让 staged jar 走 SERVICE 层（classpath 上的变换服务 jar），避开 mod 层的读边限制——但要注意
   之前的 split package/export 报错。
3. 26.x 还有 Java 25、`optionsof.txt`、`optifine/**`（`OptiFineResourceLocator`）三件事。
### 突破：1.21.6（N/A）现在能启动（2026-10-20）

两处修复让 `1.21.6 + Forge 56.0.9 + OptiFine J6_pre3` 从"启动即死"变成
**`Setting user` + `Sound engine started` + 250 条 `[OptiFine]` + 0 崩溃报告 + stderr 0 字节**
（OptiFine 自己报 `Forge version: 56.0.9`）。

1. **`OwnRefs`**：把 OptiFine 自有类里对 `net/minecraftforge/**`、`net/neoforged/**` 的**类字面量**
   （`ldc Type`）换成 `Object.class`。1.21.6 的自有类里只有 3 个文件提到 Forge，致命的是
   `net.optifine.reflect.Reflector` 里对 `net.minecraftforge.eventbus.api.Event` 的类字面量——
   模块读边拿不到，就干脆不要硬链接（OptiFine 的 Reflector 本来就"类不存在"当正常情况）。
2. **`ForgeAccessTransformers` 漏了类级 AT**：Forge 的 cfg 里有 `public a.b.C` 这种只有两个 token 的行，
   之前用 `parts.length < 3` 直接跳过，于是 `ModelDiscovery$ModelWrapper` 没被 public 化，
   报 `IllegalAccessError: failed to access class ... from class ModelContext`。
   现在类级授权也会应用（1.21 上 AT 授权数 335 → 392，重放到的类 21 → 39，回归通过）。

1.21 回归：`Dev joined the game`、0 崩溃、161 条 `[OptiFine]`，确认没有副作用。

### 1.21.6 进世界的下一个阻塞

进世界时 `Dev joined the game` 已出现，随后崩溃：

    NoSuchMethodError: 'boolean BlockModelPart.useAmbientOcclusion(BlockState, RenderType)'
      at ModelBlockRenderer.renderModel
      at ModelBlockRenderer.tesselateBlock

我们替换的 `BlockModelPart`（来自 OptiFine 载荷，`extends IForgeBlockModelPart`）只有
`useAmbientOcclusion()`，没有 Forge 那个带 `(BlockState, RenderType)` 的重载——说明该重载是 Forge
**运行时**才加上去的，而我们用 OptiFine 的补丁整类替换后丢掉了它。下一步：要么让 Forge 的补丁再叠加一次
（确认它是不是 Mixin/transformer），要么在 `OwnRefs` 之外加一遍"保留 Forge 后加成员"的处理
（例如从 Forge 的 client jar 里取同名类做成员并集）。
### 0.5.0：七条 1.21.x 线全部实测通过（2026-10-20）

| MC | Forge | OptiFine | 官方 Forge 列 | 启动 | 进世界 |
|---|---|---|---|---|---|
| 1.21 | 51.0.33 | `J1_pre9` | N/A | 是 | 是 |
| 1.21.6 | 56.0.9 | `J6_pre3` | N/A | 是 | 是 |
| 1.21.7 | 57.0.3 | `J6_pre7` | N/A | 是 | 是 |
| 1.21.8 | 58.1.26 | `J6_pre13` | 兼容 | 是 | 是 |
| 1.21.9 | 59.0.5 | `J7_pre2` | N/A | 是 | 是 |
| 1.21.10 | 60.1.18 | `J7_pre9` | 兼容 | 是 | 是 |
| 1.21.11 | 61.2.4 | `J9_pre4` | 兼容 | 是 | 是 |

每条都是 `Setting user` + `Sound engine started` + `Dev joined the game` + 0 崩溃报告 + stderr 0 字节，
OptiFine 自己打印对应的 `Forge version:`。1.21.7/8/9/10/11 都**不需要新增兼容补丁**，说明管线本身是稳的。

rig 经验：NeoForge 21.7 那个 13.6 MB 的世界会在 `Preparing spawn area: 51%` 卡住，换同实例的
`CaptureWorld`（3.8 MB）秒进——卡的是世界不是加载器。
### 26.x：环境就绪，卡在一处接口注入（2026-10-20）

- 已下载 **JDK 25**（`build/jdk25`，Temurin 25.0.4.1）——26.x 必需，JDK 27 上 Forge 64 会因
  `Module.implAddExportsOrOpens` 缺失报错。
- **对照组**：纯 Forge 26.1.2（64.1.5）+ JDK 25 → `Setting user` + `Sound engine started`、0 崩溃，
  说明 rig 本身没问题。
- **带 OptiForge**：仍然
  `NoClassDefFoundError: net/minecraftforge/client/extensions/IForgeVertexFormat`，抛点是游戏类
  `com.mojang.blaze3d.vertex.DefaultVertexFormat.<clinit>`。
  - 我们产出的 `DefaultVertexFormat`（OptiFine 载荷）里**没有任何** Forge 引用（扫过常量池），
    基包 jar（`versions/26.1.2-forge-64.1.5/26.1.2-forge-64.1.5.jar`）里的同名类也**没有**实现该接口
    → 说明这个接口是 Forge 在运行时（Mixin/transformer）后加的。
  - 已实现"并集"（`mergeInPlaceAdditions`：把 transform 入参里多出来的接口/方法/字段并进我们的结果），
    但**入参里也没有**该接口 → 说明它是在我们之后才被加上的，或者由另一种机制（AT+运行时注入）完成。
    并集本身无害：1.21.11 回归仍 `Dev joined the game`、0 崩溃。
- 下一步：在 Forge 64 里定位给 `DefaultVertexFormat` 加 `IForgeVertexFormat` 的那段代码
  （大概率是 forge 的 mixin 配置），确认它在我们之后运行却没生效的原因；或直接由 OptiForge
  按"类名 → 应实现的接口"补上（先只补这一个）。另需照旧补 `optifine/**` 的
  `OptiFineResourceLocator`（26.x 的 Reflector 报 "Class not present"）。
### 本轮发现的两个"验收集成"问题（重要）

1. **实例 `mods/` 里的旧 OptiForge jar 会被一起加载**：每次测试都把新 jar 拷进去，但旧的
   `OptiForge-0.2.0.jar` 一直在，Forge 会把两个都加载，实际跑的是**旧代码**（表现为 pack 目录名一直是
   `v2-…`，而源码已经是 v3）。**从今以后每次启动前清掉除被测 jar 之外的所有 `OptiForge-*.jar`。**
2. **pack 缓存键只看输入 jar 的哈希**，不含"处理逻辑版本"，所以旧缓存会被无限复用——`OwnRefs`、
   类级 AT、`CompatFixes` 这些包构建期的修复在旧缓存上**根本没跑过**。已把
   `PACK_VERSION` 提到 `v3`（改处理逻辑时必须再提）。

这两点意味着：**上一轮 1.21.7 / 1.21.8 / 1.21.9 / 1.21.10 / 1.21.11 的"进世界"需要在干净环境下重验**。
已经用干净环境（单 jar + 新建 v3 pack）重验通过的是：**1.21（51.0.33）**、**1.21.6（56.0.9）**、
**1.21.7（57.0.3）**、**1.21.8（58.1.26）**、**1.21.9（59.0.5）**、**1.21.10（60.1.18）**、**1.21.11（61.2.4）**——
七条线全部是 `Dev joined the game` + 0 崩溃 + stderr 0 字节，pack 目录都是 `v3-…`。
工具：`tools/rig-verify.ps1` 负责"清掉旧 jar、清 pack、跑一次、从日志里抓证据"，避免再被试运行环境误导。

### `mergeInPlaceAdditions` 的坑

为了不丢别的 transformer 已加到类上的接口/成员，transform 现在把入参里多出来的接口/方法/字段并进结果。
第一版把**原版的 `<clinit>`** 也并了进来，而 OptiFine 有时把原版静态字段改成实例字段
（`BreezeWindLayer.TEXTURE_LOCATION`），于是 `IncompatibleClassChangeError: Expected static field`。
现在**跳过 `<clinit>`/`<init>`**，1.21 与 1.21.6 干净环境下均通过。
### 26.1.2 的真实首因（本轮定位）

用 `-Xlog:class+load=info` 跑完后，日志里**第一个**异常不是 `IForgeVertexFormat`，而是：

    java.lang.IllegalArgumentException: wrong number of arguments: 4 expected: 5
      at net.optifine.reflect.Reflector.callLong
      at com.mojang.blaze3d.platform.Window.<init>(Window.java:113)

即 OptiFine 通过反射调 `ImmediateWindowHandler.setupMinecraftWindow`（4 个参数），而 Forge 26 里这个方法
变成了 **5 个参数**。这条只是 OptiFine 记的 WARN；随后 Forge 打 `Preparing crash report`，崩溃报告里的
`NoClassDefFoundError: IForgeVertexFormat` 是**后续**错误，不是首因。

下一步（二选一）：

1. 在 `CompatFixes` 里给 `net.minecraft.client.Minecraft`/`Window` 的 Reflector 调用补上第 5 个参数
   （需要先确认真实签名：`javap` Forge 26 的 `ImmediateWindowHandler`）；
2. 或者让 OptiFine 跳过 `ImmediateWindowHandler` 路径（Forge 26 自己的窗口处理接管），代价是 early-window
   行为可能与 OptiFine 预期不同。

另外 26.x 还缺 `optifine/**`（`OptiFineResourceLocator`）的 staging：日志里 OptiFine 自己报
`(Reflector) Class not present: optifine.OptiFineResourceLocator`。
### 26.x：窗口反射已修，剩下 `IForgeVertexFormat`（本轮）

已实现并生效（`compat fixes: 1`，日志有 `[OptiForge] compat fix in com.mojang.blaze3d.platform.Window:
bypassed ImmediateWindowHandler.setupMinecraftWindow (arity changed on 26.x) x1`）：
在 26.x 上把 OptiFine `Window` 里那个 4 参数的反射调用改成直接返回 `0`，`Window` 会把 0 当作
"没有 early window"，回落到原版窗口创建。之前那条 `wrong number of arguments: 4 expected: 5` 消失。

（顺带修了两处：MC 版本必须在**建包之前**就已知，现在作为参数传进 `prepare()`，不再依赖静态字段；
版本门控的 compat 规则只有 `mcVersion` 以 `26.` 开头时才启用，所以 1.21.x 七条线不受影响。）

**剩下唯一阻塞**：`DefaultVertexFormat.<clinit>(第 9 行)` 触发定义某个类时，
`NoClassDefFoundError: net/minecraftforge/client/extensions/IForgeVertexFormat`（`defineClass1` 处）。
已确认该名字**不在**我们产出的任何 class、`own` 类、基包 jar、26.1.2 profile 的 40 个库里；
需要下一步用 `-Xlog:class+load=info` 找到**正要被定义的那个类**（日志里 `class,load` 的那一行紧挨着报错），
再看它为什么带上这个接口——大概率是 Forge 的 `minecraft` 模块读边问题（`forge` 模块不可读）。
### 26.1.2 现在能到标题界面（本轮）

两处修复叠加后，`26.1.2 + Forge 64.1.5 + OptiFine K1_pre2`（JDK 25）从"窗口创建前就崩"变成：

    Setting user            : 1
    Sound engine started    : 1
    [OptiFine] lines        : 195
    crash reports           : 0

1. **窗口反射**：`Window` 里对 `ImmediateWindowHandler.setupMinecraftWindow` 的 4 参数反射调用改为返回 0，
   回落到原版窗口创建（见上一节）。
2. **摘掉运行时不存在的外部接口**（`ForgeInterfaces`）：OptiFine 26.x 的补丁会让 `VertexFormat`、
   `PoseStack`、`GpuTexture`、`Font`、`GuiGraphics` 等 `implements net.minecraftforge.client.extensions.IForge*`，
   而 Forge 64 的 jar 里**这些接口已经不存在**（1.21.x 的 universal 都还有）。做法：用"本次启动版本的
   jar 集合"建一个类名索引，补丁类里凡是 `net/minecraftforge/**`、`net/neoforged/**` 的接口在索引里找不到就摘掉。
   26.1.2 上摘掉 1 个类（`VertexFormat`），1.21.7 上索引 51952 个类、摘掉 0 个（接口都在，行为不变，回归通过）。

   **注意**：索引必须限定在"本次启动的 Forge 版本"的 jar；一开始用了整个 rig 的 libraries，1.21.x 的 universal
   让索引误报"存在"，结果在 1.21.7 上把真接口摘掉、直接把已验证的线弄坏（已修复并回归）。

**进世界仍未达成**：世界开始加载（`world_gen_settings.dat` 读不到只是 NeoForge 的文件差异），但 200 秒内
没出现 `joined the game`，像是卡在加载/生成阶段。
### 26.1.2 已经能进世界，但进世界后立刻撞 Forge 的 loot 断言（本轮）

用一个**由 Forge 26.1.2 专用服务器生成的世界**（`--installServer` + 首次启动生成）后：

    [OptiFine] Forge version: 64.1.5
    [OptiFine] Disable Forge light pipeline
    Dev joined the game            <-- 进世界成功
    [OptiFine] lines : 203

进世界后 ~0.2 秒，**集成服务器**崩：

    IllegalStateException: Can not retrieve LootModifierManager until resources have loaded once.
      at ForgeInternalHandler.getLootModifierManager
      at ForgeHooks.modifyLoot
      at LootTable.getRandomItems
      at BlockBehaviour.getDrops

**对照**：同一个世界、纯 Forge 26.1.2（无 OptiFine）→ `joined: True`、**0 崩溃**。所以这是 OptiFine
影响资源重载时序导致 Forge 的 `LootModifierManager` 还没初始化就去掉落物。下一步查 OptiFine 26.x 对
资源重载/`ReloadableResourceManager` 的补丁是否吞掉了 Forge 的 reload listener 事件。

rig 经验（有用）：26.x 用 NeoForge 的世界会卡在 `world_gen_settings.dat` 读不到；**用 Forge 自己的
server 生成一个世界**再复制到客户端的 `saves/` 就正常（这条也解释了之前 26.1.2 一直"进不了世界"）。
### 0.6.0：八条线干净通过，1.20.6 一次通过（2026-10-20）

新增 **1.20.6 + Forge 50.2.14 + OptiFine `1.20.6 J1_pre18`**：`joined the game`、141 条 `[OptiFine]`、
0 崩溃、`v3` pack——**不需要任何新修复**。

当前干净通过的组合（都是 `Dev joined the game` + 0 崩溃 + stderr 0 字节）：

| MC | Forge | OptiFine | 官方 Forge 列 |
|---|---|---|---|
| 1.20.6 | 50.2.14 | `J1_pre18` | 兼容 |
| 1.21 | 51.0.33 | `J1_pre9` | N/A |
| 1.21.6 | 56.0.9 | `J6_pre3` | N/A |
| 1.21.7 | 57.0.3 | `J6_pre7` | N/A |
| 1.21.8 | 58.1.26 | `J6_pre13` | 兼容 |
| 1.21.9 | 59.0.5 | `J7_pre2` | N/A |
| 1.21.10 | 60.1.18 | `J7_pre9` | 兼容 |
| 1.21.11 | 61.2.4 | `J9_pre4` | 兼容 |

边界状态：`26.1.2`（N/A）能启动 + 进世界，但进世界后撞 Forge 的 `LootModifierManager` 断言
（纯 Forge 对照不崩）；`1.20.1` 只验证了启动。
### 26.1.2 的 loot 断言：查到的结论（下一轮从这里继续）

- `ForgeEventFactory.onResourceReload(...)` 负责 post `AddReloadListenerEvent`，
  而调用它的 `ReloadableServerResources`（在 Forge 的 client jar 里，二进制补丁过）**不在我们的补丁集**
  ——所以钩子没丢，事件应该照常发。
- 因此这是**时序**问题：quickPlay 进世界时，集成服务器的资源重载还没跑完（OptiFine 的
  ResourcePack/资源加载把它推后了），服务器线程先算掉落物 → `LootModifierManager` 还是 null → 断言。
- 纯 Forge 对照同世界不崩，说明差异确实来自 OptiFine 的资源处理路径。

下一轮候选：
1. 让 OptiFine 的资源重载与 `AddReloadListenerEvent` 的先后关系回到原版（看 OptiFine 26.x 对
   `ReloadableResourceManager.createReload`/`CloseableResourceManager` 的补丁）；
2. 或在 `ForgeInternalHandler.getLootModifierManager` 上做兜底（Forge 的类，我们可以 transform：
   `INSTANCE` 为空时返回一个空的 manager——需要先确认 `LootModifierManager` 能不能无参构造）；
3. 或延迟"进世界"（不可控，跳过）。
### 1.21.1：进世界后 `Direction.getUpdateOrder()` NPE（本轮发现，未修）

`1.21.1 + Forge 52.1.20 + OptiFine J1_pre9`（官方 N/A）能启动、能进世界，但进世界后 ~0.2s：

    NullPointerException: Cannot invoke "java.util.List.iterator()" because the return value of
    "net.minecraft.core.Direction.getUpdateOrder()" is null
      at Level.updateNeighbourForOutputSignal

- 我们产出的 `Direction`（OptiFine 补丁版）里**没有** `getUpdateOrder`；运行时能调到它说明是 Forge 的 Mixin
  补的，但它依赖的静态数据没被初始化——即"整类替换 + 只并成员、不并 `<clinit>`"的后果。
- 试过 `-Doptiforge.skipClasses=net.minecraft.core.Direction`（本轮新增的诊断开关）：能跳过替换，但 OptiFine
  自己的 `RenderEnv` 又需要 OptiFine 给的 AT（`Direction.VALUES` 可访问）→ `IllegalAccessError`。所以不能简单跳过。
- 正确的下一步：合并时**把入参 `<clinit>` 里只初始化"我们缺失字段"的那部分搬过来**（不能整段并，避免二次初始化）。

顺带确认：1.21.1 的基包本来就选的是 `1.21.1-forge-52.1.20.jar`（Forge 的 client jar），不是原版 jar——
`findBaseJar` 现在也显式优先 Forge client jar（对其它线无影响）。
### 26.2 也测了（本轮）：能启动 + 进世界，随后崩；两处尝试已回退

- `26.2 + Forge 65.1.5 + OptiFine K2_pre4`（JDK 25）：`Setting user`、`Sound engine started`、
  192~200 条 `[OptiFine]`、`Dev joined the game`（世界用 Forge 26.2 专用服务器生成）。
- 进世界后客户端崩 `IllegalAccessError: LevelExtractor tried to access private method
  LevelRenderer.weatherEffectRenderer`——Forge 26.2 的 AT 里有收窄行
  `private-f net.minecraft.client.renderer.LevelRenderer weatherEffectRenderer`，我们原样应用后把方法变成 private。
  - 尝试"AT 只放宽不收窄"：26.2 的这个错消失了，但**已验证的 1.21.7 立刻回归**（1 崩溃、进不了世界），
    所以已回退。正确做法是按行/按版本判断哪条收窄是给同包调用者用的，而不是全局策略。
  - 修好 AT 之后 26.2 的下一个错变成 `NoSuchMethodError: Gui.popLayer()`（`Screen.onClose` → `Gui`），
    与我们替换 `Gui` 后丢掉 Forge 运行时补的方法同类。
- 1.21.1 的 `<clinit>` 字段初始化合并也试过：抽取语句时用"行号标签"当边界不成立，
  在 `ResourceLocation.<clinit>` 产生 `VerifyError: Operand stack underflow`，已回退。正确做法需要
  **栈模拟**来确定语句起点。

两处实验都已回退，`tools/build.ps1` / 1.21.7 回归通过（`joined the game`、0 崩溃）。
### 26.x：AT 收窄按版本处理（本轮），`popLayer` 类问题仍在

- AT 重放现在**只在 26.x 上"只放宽不收窄"**（`ForgeAccessTransformers` 的 `widenOnly`，由 `mcVersion`
  决定）。效果：26.2 的 `IllegalAccessError: LevelExtractor -> private LevelRenderer.weatherEffectRenderer`
  消失，崩溃数 2 → 1；1.21.x 行为完全不变（1.21.7 复查 `joined the game`、0 崩溃）。
- 26.2 剩下的错是 `NoSuchMethodError: Gui.popLayer()`（`Screen.onClose` 调用）。查过：**基包 jar 里的
  `Gui` 也没有 `popLayer`**，所以它是 Forge 运行时加给 `Gui` 的方法，而我们整类替换后它没生效——
  和 1.21.1 的 `Direction.getUpdateOrder()` 同一类问题（Mixin 在我们之后注入，注到我们替换的类上不成）。
- 试过让 transformer **投 DEFER**（期望最后运行、能看到 Forge 的注入）：ModLauncher 直接
  `VoteDeadlockException`（`ClassTransformer.performVote`）。该开关 `-Doptiforge.deferVote=true` 保留但默认关闭，
  结论记在这里：这条路不通。

下一步（真解法）：把"整类替换"改成**差异应用**——构建期算出 OptiFine 补丁相对基包的差异，运行时把差异
应用到 Forge 处理过的类上，而不是用我们的整份字节替换；这样 Mixin 的注入天然保留。
### 26.x：父类被补丁改回 Object 的问题修好了（本轮）

- 现象：26.2 进世界后 `NoSuchMethodError: Gui.popLayer()`。查证：Forge 的 client jar 里
  `Gui extends net.minecraftforge.client.gui.overlay.ForgeLayerInstance`（`popLayer` 继承自它），
  而 **OptiFine 的补丁输出把父类写回了 `Object`**（它的 xdelta 以原版为基准）。
- 修法（`OptifineClassTransformer`）：合并时若我方父类是 `Object` 而入参（Forge 处理过）的父类不是，
  **采纳入参的父类**，并把构造器里的 `invokespecial java/lang/Object.<init>()V` 改写成
  `ForgeLayerInstance.<init>(Minecraft)`（`Gui` 构造器第一个参数就是 `Minecraft`）。
  不重写会得到 `VerifyError: Bad <init> method call ... Type java/lang/Object is not assignable to Gui`。
- 结果：**26.2 的 `popLayer` 错误消失**，进世界后剩下的唯一崩溃就是与 26.1.2 相同的
  `LootModifierManager` 时序断言——**两条 26.x 线现在收敛到同一个问题**。
- 回归：1.21.7 这条规则不触发（无 `adopting superclass` 日志），仍 `joined the game`、0 崩溃。
### 0.7.0：26.2（N/A）也干净通过（2026-10-20）

`26.2 + Forge 65.1.5 + OptiFine K2_pre4`（JDK 25）：`Setting user`、`Sound engine started`、
**`Dev joined the game`**、200 条 `[OptiFine]`、**0 崩溃报告**。

这一步靠两个修复：

1. **父类被补丁改回 Object**（上一轮）：`Gui extends ForgeLayerInstance` 被 OptiFine 的补丁写回 `Object`，
   合并时采纳入参父类并重写构造器 `super` 调用。
2. **loot 管理器时序兜底**（本轮，`RuntimePatches`）：26.x 上集成服务器会在资源重载完成前 tick，
   `ForgeHooks.modifyLoot` 调 `ForgeInternalHandler.getLootModifierManager()` 抛断言。
   给这个方法加 `catch (Throwable)` → 返回未修改的掉落物；管理器在时行为不变，不在时掉落物只是不经过
   全局 loot modifier，而不是把世界打死。仅 26.x 启用。

26.1.2 在 loot 兜底后继续往前：现在崩在 `EntityRenderer.submitNameDisplay` 的
`NullPointerException: renderNameplateEvent is null`（Forge 的 `HasResult`/`Result` 事件对象为空），
下一轮就从这里继续。
### 0.8.0：26.1.2 也干净通过（十条第 6 条 N/A）

`26.1.2 + Forge 64.1.5 + OptiFine K1_pre2`（JDK 25）：`joined the game`、218 条 `[OptiFine]`、**0 崩溃**。

它的最后一处是 `EntityRenderer.submitNameDisplay` 的
`NullPointerException: renderNameplateEvent is null`：

- OptiFine 26.1.2 的反射调用 `Reflector.ForgeEventFactoryClient_fireRenderNameTagEvent` **传 6 个参数**，
  而 Forge 64 里的 `ForgeEventFactoryClient.fireRenderNameTagEvent` 只有 **5 个** → 反射器认为"方法存在"
  但调用返回 null → NPE。
- 修法：建包时用 ASM **实测该方法的参数个数**（`ForgeInterfaces.maxParameterCount`），
  26.x 上 `arity < 6` 就把那段 `exists()` 判定改成 false，走原版名牌路径（判定前 `show`/`content` 已经算好）。
  诊断里会打印 `nameplate event arity: 5 (reflector bypassed)`。
- 顺带把 `OwnRefs`（中和外部类字面量）改成**只中和"本次启动的 jar 里不存在"的类**：之前一刀切导致 26.1.2
  的 `ForgeEventFactoryClient` 字面量也被换成 `Object`。Event 这类真正读不到的仍然被中和（eventbus 是独立
  artifact，不在索引里），所以 1.21 的修复不受影响——1.21 回归 `joined the game`、161 条、0 崩溃。

26.2 同版复验：315 条 `[OptiFine]`、0 崩溃。
### 0.9.0：1.21.1 也干净通过（十一路第 7 条 N/A）

`1.21.1 + Forge 52.1.20 + OptiFine J1_pre9`（JDK 21）：`joined the game`、172 条 `[OptiFine]`、**0 崩溃**。

最后两处：

1. **被采纳字段的惰性默认值**：`Direction.getUpdateOrder()` 是从入参（Forge 处理过）并进来的方法，
   它读的静态字段 `UPDATE_ORDER` 由原版 `<clinit>` 初始化，而我们不并 `<clinit>` → 返回 null。
   现在合并时为"被采纳方法读取的被采纳字段"插入 `if (FIELD == null) FIELD = <空容器>;` 守卫
   （数组 → 空数组，`Map` → `HashMap`，`List`/`Collection` → `Collections.emptyList()`）。
2. **清掉 `final`**：那个字段是 `static final`，从别的（非 `<clinit>`）方法写它会
   `IllegalAccessError: Update to static final field ... attempted from a different method`，
   所以加守卫时同时 `& ~ACC_FINAL`。

另外 `tools/rig-verify.ps1` 的"进世界"检测补上了新版本的情况：MC 26 的进服消息走可翻译组件，
日志里是本地化文本（`Dev加入了游戏`），脚本改为同时认 `logged in with entity id`。

回归：1.21.7（`joined the game`、250 条、0 崩溃）、26.2（`logged in with entity id`、0 崩溃、315 条）。

1.20.1 的进世界仍未成功：**`--quickPlaySingleplayer` 在 Forge 47 下不触发**（日志里只有启动完成，
没有任何世界加载动作），属于测试环境限制；该线启动本身已验证。
### 1.20.1 进世界：三种自动方式都试过（环境限制）

`1.20.1 + Forge 47.4.23 + OptiFine I6` 的**启动**一直是通过的（112 条 `[OptiFine]`、0 崩溃、OptiFine 在改
Forge 配置）。进世界在本测试环境里试过三种方式，**都没有触发世界加载**：

1. `--quickPlaySingleplayer=CaptureWorld`：参数确实送到了游戏（日志 args 可见），但 1.20.1 没有任何反应；
2. `--server 127.0.0.1 --port 25566`（配一个 Forge 1.20.1 专用服务器，世界已生成）：客户端不发起连接；
3. `--quickPlayMultiplayer 127.0.0.1:25566`：同样不发起连接。

服务器端 `Done (11.277s)` 正常，说明服务器没问题；是 Forge 47 客户端对这几个参数的支持问题（1.20 之后
这些入口改成了 quickPlay 系列，Forge 47 的 `Main` 补丁似乎没有把它们接上）。**这不是加载器的问题**，
但本环境无法自动验证，记录在此以免误判成"通过了"。
### 最终全量回归（0.9.0 单 jar + 清空 pack，逐条重跑）

| MC | Forge | OptiFine | 官方 Forge 列 | 进世界 | 崩溃 | OptiFine 日志 |
|---|---|---|---|---|---|---|
| 1.20.6 | 50.2.14 | `J1_pre18` | 兼容 | 是 | 0 | 132 |
| 1.21 | 51.0.33 | `J1_pre9` | **N/A** | 是 | 0 | 161 |
| 1.21.1 | 52.1.20 | `J1_pre9` | **N/A** | 是 | 0 | 172 |
| 1.21.6 | 56.0.9 | `J6_pre3` | **N/A** | 是 | 0 | 249 |
| 1.21.7 | 57.0.3 | `J6_pre7` | **N/A** | 是 | 0 | 250 |
| 1.21.8 | 58.1.26 | `J6_pre13` | 兼容 | 是 | 0 | 237 |
| 1.21.9 | 59.0.5 | `J7_pre2` | **N/A** | 是 | 0 | 236 |
| 1.21.10 | 60.1.18 | `J7_pre9` | 兼容 | 是 | 0 | 226 |
| 1.21.11 | 61.2.4 | `J9_pre4` | 兼容 | 是 | 0 | 146 |
| 26.1.2 | 64.1.5 | `K1_pre2` | **N/A** | 是 | 0 | 210 |
| 26.2 | 65.1.5 | `K2_pre4` | **N/A** | 是 | 0 | 199 |

（26.x 需要 JDK 25；进世界用 `logged in with entity id` 判定，因为 26 的进服消息经过了本地化。）

唯一未复现进世界的是 `1.20.1 + Forge 47.4.23`：启动通过（112 条 `[OptiFine]`、0 崩溃），但 Forge 47
客户端不响应 `--quickPlaySingleplayer` / `--server` / `--quickPlayMultiplayer` 三种自动进服方式，
属于本测试环境限制（专用服务器 `Done (11.277s)` 正常）。
### 1.20.2（矩阵里最后一条现代 N/A 线）：本轮现状

- 该线只有 1 个构建：`preview_OptiFine_1.20.2_HD_U_I7_pre1.jar`，官方标 `Forge N/A`；Forge 侧装了 48.0.1，
  世界用 Forge 1.20.2 专用服务器生成。
- rig 最初缺少 Forge 生成的 vanilla 映射 jar（`client-1.20.2-…-srg.jar` 等）：**必须先把原版 1.20.2 的
  jar/json 放进安装器 scratch 的 `versions/1.20.2/`，再跑 `--installClient`**，否则 `--installClient` 不会
  产出它们（这就是 STATE 里那条"安装器不下载原版"的坑的延伸）。补齐后启动能走更远（22 条 `[OptiFine]`）。
- 当前停在：
  `IllegalAccessError: Update to non-static final field net.minecraftforge.client.gui.overlay.ForgeGui.f_291320_
   attempted from a different class (ForgeGui) than the field's declaring class`
  （`ForgeGui.<init>` 来自 `Minecraft.<init>`）。这个类**不在我们的补丁集**里，怀疑是修复 rig 库时引入了
  重复的 ForgeGui 定义（同名类被两个 loader 定义），下一轮先核对 rig 的库是否有重复 jar。
### 1.20.2 的 ForgeGui 错误：定位到"只有 OptiFine 在场才出现"

三组对照（都在同一个 rig、同一个 Forge 1.20.2-48.0.1）：

| 组合 | 结果 |
|---|---|
| 纯 Forge 1.20.2（无 OptiForge、无 OptiFine） | 正常：`Setting user` + `Sound engine started`、0 崩溃 |
| 有 OptiForge、**没有** OptiFine | 正常：`Setting user`、0 崩溃 |
| 有 OptiForge + OptiFine `1.20.2 HD_U_I7_pre1` | `IllegalAccessError: Update to non-static final field ForgeGui.f_291320_ attempted from a different class (ForgeGui)` |
| 同上，且 `-Doptiforge.skipClasses=net.minecraft.client.Minecraft` | 同一个错误 → 与"是否替换 Minecraft"无关 |

已排除：`ForgeGui` **不在**我们的补丁集、我们的 staged mod jar 里**没有** `net/minecraftforge/**` 类、
OptiFine jar 里也没有 `ForgeGui` 的补丁条目（只有 `notch/net/minecraftforge/client/extensions/IForgeGuiGraphics.class`
这种它自带的 stub）。所以这是 **OptiFine 1.20.2 这个构建与 Forge 48 的相互作用**，不是加载器对它做了错误替换。
该线只有这一个构建，若以后有新的 1.20.2 构建可以再试。
### 0.9.1：修两个只在"版本隔离启动器"上暴露的问题

用户用 PCL 的 `versions/1.20.1-Forge_47.4.20/` 实例测试时出现
`VerifyError: Bad invokespecial instruction: interface method reference is in an indirect superinterface`
（`Mob.lambda$jumpInFluid$4` → `IForgeLivingEntity.jumpInFluid`），而同一组合在测试环境正常。

两个原因，都在"库目录定位"上：

1. **`libraries` 在上两级**：PCL 的实例目录是 `.minecraft/versions/<id>`，库在 `.minecraft/libraries`。
   `LaunchPaths` 原来只查 `gameDir/libraries` 和上一级，于是类名索引几乎为空。
2. **空索引导致误删**：索引不全时 `ForgeInterfaces.strip` 把**真实存在**的 Forge 接口当成"运行时没有"
   从补丁类上摘掉（那次摘了 10 个，`Mob` 的 `IForgeLivingEntity` 就在里面）→ `invokespecial` 的
   直接父接口要求不满足 → VerifyError。

修法：`LaunchPaths` / `findBaseJar` 都**向上最多找 4 层**的 `libraries`；另外新增 `SuperInterfaceFixer`
（建包期发现 `invokespecial` 到接口方法却没有声明该接口时补上，作为兜底）；`PACK_VERSION` 提到 `v4`，
让所有旧缓存重建。

实测（用户同实例、Java 22、PCL profile）：`Setting user`、`Sound engine started`、112 条 `[OptiFine]`、
0 崩溃；索引 38351 个类、误删 0 个。回归：1.21.7 仍 `joined the game`、0 崩溃。
### 0.9.2：视频设置界面崩溃（OptiFine 改父类后误并了旧继承链的方法）

用户点"视频设置"时崩：

    VerifyError: Bad invokespecial instruction: current class isn't assignable to reference class.
      at VideoSettingsScreen.m_6050_(DDD)Z @82

原因：OptiFine 的 `VideoSettingsScreen` 被**改父类**成 `net.optifine.gui.GuiScreenOF`，
而运行时合并把原版（父类 `OptionsSubScreen`）的 `mouseClicked`（`m_6050_`）也并了进来——
里面的 `super.mouseClicked(...)` 指向已经不在继承链上的类 → 校验失败。

修法：合并时若**父类不一致**（`hierarchyChanged`），跳过所有含 `super.` 调用（`invokespecial` 到非自身类）
的方法。离线验证：对同一份入参，合并后不再包含 `m_6050_`。
### 0.9.3：OptiFine 文本显示成键名（mod jar 没有 pack.mcmeta）

现象：视频设置里 OptiFine 的条目是键名（`of.options.AO_LEVEL`、`of.options.DYNAMIC_LIGHTS`、
`of.options.shadersTitle`…），原版条目正常。截图确认后看日志，有两处线索：

1. 启动警告界面：`optiforge-optifine-classes.jar failed to load a valid ResourcePackInfo`；
2. 日志：`Missing metadata in pack mod:optiforge_optifine_classes`。

原因：我们 stage 的 jar 只有 `assets/**` 而没有 `pack.mcmeta`，Forge 不把它注册成资源包，于是
OptiFine 的 `Lang.resourcesReloaded()` 读不到 `assets/minecraft/optifine/lang/<locale>.lang`
（OptiFine 的 UI 文本全在这些 `.lang` 里，`zh_cn.lang` 的 672 个键是齐的，所以不是翻译缺条目）。

修法：stage 时写入 `pack.mcmeta`（`pack_format` 按 MC 版本给：1.20.1 → 15 等），`PACK_VERSION` → `v5`。
验证：两条警告都不再出现，`pack v5-…` 正常构建，118 条 `[OptiFine]`、0 崩溃。
### 0.10.0：mod 身份、协议、缺失 OptiFine 时的提示、版本号修正

- **modId 改为 `optiforge`**（原来是 `optiforge_optifine_classes`），`displayName="OptiForge"`，
  mods 列表里就是一个叫 OptiForge 的 mod；描述与 GitHub 仓库一致
  （"OptiFine on Forge, with Forge Mod Loader loaded alongside."）。
- **协议改为 MPL 2.0**（`mods.toml` 的 `license` 字段 + 仓库根目录 `LICENSE`）。
- **没有 OptiFine 时**：创建 `<game>/optiforge/`，写入 `PUT-OPTIFINE-HERE.txt`（中英双语，含下载地址与
  "不要放 mods/" 的说明），同时清掉上一轮遗留的 `mods/optiforge-optifine-classes.jar`；找到 OptiFine 后
  自动删除该提示文件。实测：无 OptiFine → 目录+提示文件出现、游戏按原版 Forge 启动、0 崩溃；
  放回 OptiFine → 提示文件消失、132 条 `[OptiFine]`、0 崩溃。
- **版本号修正**：`Diagnose.VERSION` 原来是硬编码的 `0.1.0`（诊断报告和生成的 mods.toml 都跟着错）。
  现在由构建写入 `optiforge/version.txt`（`build.ps1` 与 Gradle `writeVersion` 两处），运行时读取；
  实测报告与 mods.toml 均为 `0.10.0`。
### 0.11.0：缺 OptiFine 改成游戏内提示（照 OptiFabric 的做法），并给生成 jar 起可读名字

OptiFabric 的做法（`MixinTitleScreen`）：缺 OptiFine 时在标题界面打开一个 ConfirmScreen（红色标题），
带"打开 mods 文件夹 / 帮助"按钮。OptiForge 没有 Mixin，改成等价的实现：

- 服务仍然创建 `<game>/optiforge/`，并**总是**在 `mods/` 里生成 `OptiForge-<版本>-classes.jar`
  （缺 OptiFine 时里面只有提示类，没有 OptiFine 类），mod 列表里始终是一个 **OptiForge**；
- 生成的 mod 构造函数启动一个守护线程，等标题界面出现后弹出 ConfirmScreen：
  `OptiForge 需要 OptiFine`，正文含 `optiforge/` 绝对路径、下载地址、"不要放 mods/"，点 Yes 打开该文件夹；
  拿不到 ConfirmScreen 时退化为系统 toast，再不行只写日志，绝不崩；
- `Notice` 类随生成 jar 一起打包，并用 ASM `ClassRemapper` 重定位到 `optiforge/generated/Notice`
  （只改名字会留下指向旧类的常量池引用，实测 `IllegalAccessError: ... private field`）；
- 移除 `PUT-OPTIFINE-HERE.txt`（用户要求不要文件提示）；旧版本的 `optiforge-optifine-classes.jar`
  启动时自动删除，避免两个模组抢同一个 modId；
- `findOptifineJar` 照 OptiFabric 的挑选方式：优先文件名含 `OptiFine`，其次验证 jar 里确实有
  `net/optifine/` 类，其它 jar 会被忽略并在诊断里记录。

实测（1.20.1 + Forge 47.4.20）：缺 OptiFine → 标题界面弹出提示框、0 崩溃、mods 里只有
`OptiForge-0.11.0-classes.jar`；放回 OptiFine → 提示不再出现、132 条 `[OptiFine]`、0 崩溃。
### 0.11.1：图标（灰黑色 OF）

用户桌面的 `icon.png`（128×128，蓝底白字 OF）改色后用做图标：把蓝色字改成灰黑 (#2B2B2B)，
放在浅灰圆角底板上（#ECECEC，radius 20），缩放时保持字母原始宽高比并居中——这样在 mods 列表的深色
背景上也有对比度。

落地点：
- `src/main/resources/optiforge/optiforge_icon.png`（OptiForge jar 内）+ `docs/icon.png`（README，512）；
- 生成的 jar 根目录写 `optiforge_icon.png`，`mods.toml` 加 `logoFile="optiforge_icon.png"`
  （正常路径与"只有提示"的路径都写）；
- 实测（1.20.1）：Mods 界面显示灰黑 OF 图标，名称 OptiForge、版本 0.11.1、ModId optiforge、License MPL 2.0。
### 0.11.2：图标改成尖角

按反馈把底板的圆角去掉：浅灰 `#ECECEC` **正方形**底板（128×128，无圆角）+ 灰黑 `#2B2B2B` 的 "OF"，
字母按原始宽高比缩放到 92×49 并居中。`docs/icon.png` 同步为 512×512（最近邻放大，保持硬边）。
### 0.12.0：mods.toml 的作者、Credits、链接与依赖

Mods 界面此前只显示名称/版本/ModId/协议，缺作者与链接。现在 `mods.toml` 由 `OptifinePack.modToml()` 统一生成
（正常路径与"只有提示"路径共用一份），包含：

    authors="Kynarain"
    credits="OptiFine by sp614x. OptiFabric (Chocohead) for the Fabric-side approach."
    displayURL="https://github.com/Kynarain/OptiForge"
    issueTrackerURL="https://github.com/Kynarain/OptiForge/issues"
    logoFile="optiforge_icon.png"
    [[dependencies.optiforge]] forge [1,) / minecraft [1.20.1,)

另外：`OptiForge-<版本>.jar` 自身的 MANIFEST 现在有 `Implementation-Title/Version/Vendor`
（`build.ps1` 与 Gradle 两处都写，`mod_authors` 出现在 `gradle.properties`）；README 增加"作者与链接"一节。

实测（1.20.1）：Mods 界面显示 Authors: Kynarain、Credits、可点击的 Homepage、License: MPL 2.0。
### 0.12.1：Credits 精简

`credits` 从"OptiFine by sp614x. OptiFabric (Chocohead) for the Fabric-side approach."缩短为
`"OptiFine by sp614x"`——mods 界面里 Credits 只写真正的上游依赖；OptiFabric 的参考关系保留在 README 的
Credits 一行里。
### 0.13.0：阶段 1 —— 1.17–1.19.4 支持

目标是把 1.17/1.18/1.19 这几代补齐（Java 17、Forge 37–45、ModLauncher 9/10）。实测已通过 5 条线：

| MC | Forge | OptiFine | 官方 Forge 列 | 结果 |
|---|---|---|---|---|
| 1.17.1 | 37.0.103 | `1.17.1 HD_U_H1` | 兼容 | 服务器端 `Dev joined the game`、79 条 `[OptiFine]`、0 崩溃 |
| 1.18.2 | 40.2.9 | `1.18.2 HD_U_H9` | 兼容 | 同上（81 条） |
| 1.19.2 | 43.2.14 | `1.19.2 HD_U_I2` | 兼容 | 同上（80 条） |
| 1.19.3 | 44.0.49 | `1.19.3 HD_U_I2_pre4` | **N/A** | 同上（106 条） |
| 1.19.4 | 45.1.0 | `1.19.4 HD_U_I4` | 兼容 | 同上（104 条） |

改动（四处都在"运行时判定"上，不是补丁逻辑）：

1. **命名空间判定改成按成员名**：原来在 `CrashReport.class` 原始字节里找 `forThrowable`，但 1.19.4 的
   局部变量表里就有这个参数名，于是被判成 official 并错误启用了重映射（用 1.21 的表）。改为用 ASM 读
   类自身的成员：`m_`/`f_` 占多 → SRG，普通名占多 → official。1.17–1.19.4 因此正确判为 **SRG**、
   重映射关闭（这几代的运行时就是"官方类名 + SRG 成员名"）。
2. **JDK 选择按 profile 的 `javaVersion`**：之前按 MC 版本猜，把 1.20.6（Forge 50 需要 Java 21）
   给了 Java 17，启动即 `UnsupportedClassVersionError: class file version 65.0`。现在读
   profile（或 parent）的 `javaVersion.majorVersion`：17 / 21 / 25。
3. **natives 按版本目录**：`launch.ps1` 改成每个版本一个 `natives-<version>` 目录，并从 **classpath 上
   真正解析出的 LWJGL 版本**解压 DLL（1.18.2 的 profile 写 3.2.1，但 classpath 去重后是 3.2.2）。
   原先共用 `natives/` 会 `[LWJGL] Incompatible Java and native library versions` 或
   `Failed to load a library`。
4. **`mods.toml` 的 minecraft 依赖放宽到 `[1.17,)`**：原来 `[1.20.1,)` 直接把 1.19.4 拦在
   "Missing or unsupported mandatory dependencies"。

配套工具：
- `tools/legacy-rig-test.ps1`：自动装 Forge 客户端+服务端、补原版 jar/库/natives、生成世界、
  用 `--server/--port` 连服，输出 `joined / serverSawJoin / crashes / optifineLines`；
- `tools/full-sweep.ps1`：把 12 条 quickPlay 线（1.20.1、1.20.6、1.21–1.21.11、26.1.2、26.2）
  逐条跑一遍并汇总。

本轮全量回归（pack v6）结果：1.20.6、1.21、1.21.1、1.21.6–1.21.11、26.1.2、26.2 共 11 条
`joined=True`、0 崩溃；1.20.1 仍只有启动验证（Forge 47 不响应 quickPlay，也没有 1.17–1.19 那样的
`--server`）。

### 阶段 1 续：1.18–1.19.4 的其余线与构建

把这条 Java 17 线剩下的版本补齐并逐条实测（都是专用服务器 + 客户端 `--server/--port` 连服，判定看服务器日志）：

| MC | Forge | OptiFine | 官方 Forge 列 | 结果 |
|---|---|---|---|---|
| 1.17.1 | 37.0.103 | `1.17.1 HD_U_H1` | 兼容 | 服务器端 `Dev joined the game`、79 条 `[OptiFine]`、0 崩溃（上一轮已验） |
| 1.18 | 38.0.14 | `1.18 HD_U_H3` | 兼容 | 服务器端 `Dev joined the game`、83 条 `[OptiFine]`、0 崩溃报告 |
| 1.18.1 | 39.1.0 | `1.18.1 HD_U_H6` | 兼容 | 服务器端 `Dev joined the game`、75 条 `[OptiFine]`、0 崩溃报告 |
| 1.19 | 41.1.0 | `1.19 HD_U_H9` | 兼容 | 服务器端 `Dev joined the game`、80 条 `[OptiFine]`、0 崩溃报告 |
| 1.19.1 | 42.0.9 | `1.19.1 HD_U_H9` | 兼容 | 服务器端 `Dev joined the game`、80 条 `[OptiFine]`、0 崩溃报告 |
| 1.19.3 | 44.1.23 | `1.19.3 HD_U_I3` | 兼容 | 服务器端 `Dev joined the game`、106 条 `[OptiFine]`、0 崩溃报告 |
| 1.19.4 | 45.0.23 | `1.19.4 HD_U_I3` | 兼容 | 服务器端 `Dev joined the game`、104 条 `[OptiFine]`、0 崩溃报告 |

`[OptiFine]` 行数落在 75–106 之间（老版本打印得比 1.21 线少，属正常），每条线都没有崩溃报告。

**MC 1.17 没有 Forge 构建**：`maven-metadata.xml` 里的 1.17 只有 `1.17.1-37.x`（37.0.0…37.1.1，共 114 个），
没有 `1.17-3x`，所以这一行没法测——不是跑失败，是没有可配的 Forge。

**`1.17.1 HD_U_G9`（官方标 N/A）走 OptiForge 也用不起来**：启动时抛

    java.lang.NoSuchMethodError: 'void net.minecraft.util.MemoryReserve.m_320811_()'

抛点是补丁后的 `CrashReport.m_127529_()`（`preload`，`Main.main` 最早期就会跑）。G9 的补丁输出引用的是
MCP 定稿前的 id `m_320811_`，而定稿的 1.17.1 里这个方法是 `m_182327_`；对照 1.18/1.18.1/1.19/1.19.1/1.19.3
的补丁输出，全是 `m_182327_`（这几条都跑通了）。所以 G9 属于**映射世代**对不上（1.17 预发布期重组过
SRG 编号），不是打补丁逻辑的问题——同代的 `H1` 就正常。将来的修法：把两份 MCP 配置按 obf 名 join，
把旧 SRG 编号重编成新 SRG 编号，再交给现有的重映射。

本轮的工具改动：

- `tools/legacy-sweep.ps1`：把 1.17–1.19.4 这几条线逐条跑一遍并汇总，**证据一律从客户端/服务器日志里读**
  （`serverSawJoin` / `crashes` / `optifineLines`），不去解析子进程的标准输出。
- `tools/legacy-rig-test.ps1`：OptiFine 下载加了重试 + `Test-Zip` 校验，三次都不过就退到 optifine.net 的
  `adloadx` → `downloadx`（一次性 token，带 `Referer`）——bmclapi 镜像对个别构建只回一个很小的桩文件，
  光靠重试过不去；Forge 安装器也先校验 zip，因为截断的安装器不会当场报错，而是在后面的
  `--installClient`/`--installServer` 阶段以 `Invalid or corrupt jarfile` 失败，最难查。
- 为什么 sweep 读日志而不抓 stdout：`Write-Host` 的输出**不经过管道**，最初那版子进程把所有行都读成
  `False / -1`（实际每次都是绿的）。

### 0.14.0：阶段 1 收尾 —— 1.18、1.18.1、1.19、1.19.1、1.19.3 与 1.19.4 的第二个构建

本轮把 1.17–1.19.4 里剩下的线与构建补齐（全部用 `tools/legacy-sweep.ps1` + 专用服务器验证）：

| MC | Forge | OptiFine | 官方 Forge 列 | 结果 |
|---|---|---|---|---|
| 1.18 | 38.0.14 | `1.18 HD_U_H3` | 兼容 | 83 条 `[OptiFine]`、0 崩溃 |
| 1.18.1 | 39.1.0 | `1.18.1 HD_U_H6` | 兼容 | 75 条、0 崩溃 |
| 1.19 | 41.1.0 | `1.19 HD_U_H9` | 兼容 | 80 条、0 崩溃 |
| 1.19.1 | 42.0.9 | `1.19.1 HD_U_H9` | 兼容 | 80 条、0 崩溃 |
| 1.19.3 | 44.1.23 | `1.19.3 HD_U_I3` | 兼容 | 106 条、0 崩溃 |
| 1.19.4 | 45.0.23 | `1.19.4 HD_U_I3` | 兼容 | 104 条、0 崩溃 |

每条的服务器端都有 `Dev joined the game` / `logged in with entity id`。

两个明确不可测的项（均已写进 README）：

- **MC 1.17**：Forge 从未发布该版本（`maven-metadata.xml` 里 1.17 线全部是 `1.17.1-37.x`），无法测；
- **OptiFine `1.17.1 HD_U_G9`（官方 N/A）**：即使走 OptiForge 也不行。它的补丁负载引用了**定稿前**的 MCP/SRG 编号
  （`MemoryReserve.m_320811_()`，而 1.17.1 定稿是 `m_182327_()`），属于映射世代问题而不是打补丁问题。
  已核对：G9 负载 3843 个 SRG token 里 582 个不在定稿映射中，H1 是 0/1067；Forge maven 只有一份 1.17.1 配置
  （`1.17.1-20210706.113038`），所以"两份配置 join 重编号"这条修法缺数据源，暂不做。

工具侧本轮的小修：
- `legacy-rig-test.ps1` 下载加重试，并在镜像返回桩文件时走 optifine.net 的 `adloadx`→`downloadx`；
- Forge 安装器下载先校验 zip（截断的安装器否则会在后面以 `Invalid or corrupt jarfile` 失败）；
- `legacy-sweep.ps1` 改为直接从客户端/服务器的日志取证据（`Write-Host` 不进管道，早先版本因此全部读成 False/-1）。
## 下一步

1. **修模块可见性**（两条线的共同根因）：给 staged mod 生成 `module-info.class` 或用
   `Module.addReads` 让它读 Forge 的模块；26.x 那侧要弄清 `minecraft` 模块为什么没读到 `forge`。
2. 备选：让 OptiFine 自有类改走 `additionalClassesLocator`（落到**未命名模块**，能读所有模块），
   staged mod 只留 assets。1.20.1 上验证过该接口会被调用（前缀带尾点即可），1.21.6 上待复测。
3. stage OptiFine jar 的 `optifine/**`（launcher 侧）一半，补上 `OptiFineResourceLocator`。
4. 用 Java 25 跑 26.x（本机需装 JDK 25）。
5. `1.20.1` 世界未加载的原因（`--quickPlaySingleplayer=RigSession` 已确认送达；本轮已发现"世界目录被拍平到
   saves/ 根"这一坑，修正后 1.21 复现成功，1.20.1 需重试）。

## 踩过的坑（写下来省一次重来）

- **Forge 安装器只装 Forge 自己的东西**：`--installClient` 会写下 `versions/<id>/<id>.json` 与
  `libraries/net/minecraftforge/**`，但**不下载原版 json 与大部分原版库**。原版 `1.21.json` 要自己放进去
  （从已有 rig 的 `versions\1.21\` 复制），否则启动器解析 `inheritsFrom` 直接失败。
- **`-Rig` 要指向带完整 libraries 的目录**：我第一次把 `-Rig` 指向安装器的临时 `.minecraft`，于是
  `Module org.apache.logging.log4j not found, required by net.minecraftforge.eventbus` —— 原版 log4j 库在
  共用 rig 的 `libraries` 里，不在安装器目录里。
- **BMCLAPI 的下载会静默截断**：`1.21/HD_U_J1/pre9` 与 `1.21.1/HD_U/J1` 各遇到一次 7 MB 的 jar 只下到
  7.0 MB / 3.1 MB / 1.7 MB，`ZipFile` 打开时报"找不到中央目录结尾记录"。实测前必须校验 zip 完整性。
- **rig 里现成的 OptiFine jar 多数是处理过的**（`optifine-OptiFine_1.20.1_HD_U_I6.jar` 只有 5.66 MB，
  原件 7.15 MB；`notch/`、`patch/assets` 已被剥掉）。量布局必须用原件，判断依据之一是 `shape` 字段。
- **PowerShell 5.1 的编码陷阱**：`Get-Content -Raw` 读无 BOM 的 UTF-8 中文文件会按 GBK 解码，再
  `Set-Content -Encoding UTF8` 写回就把整份文档写坏（DESIGN.md 被这样毁过一次，已用 UTF-8 重写）。
  改写文档一律用编辑工具，不要用 PowerShell 重写整个文件。
- Windows PowerShell 5.1 上 `@($raw | ConvertFrom-Json)` 会把整个数组包成单个元素（矩阵生成脚本踩过），
  必须先赋值再 `@()`。

## 0.15.0：阶段 2（1.13–1.16.5）与阶段 3（≤1.12.2）打通

同一套补丁/合并逻辑现在有三份产物，命名规则不变（`optiforge/` 放 OptiFine、modId `optiforge`、MPL 2.0）：

| 产物 | 面向 | 入口 | 字节码 |
|---|---|---|---|
| `OptiForge-<v>.jar` | 1.17 – 26.x | ModLauncher `ITransformationService` | Java 17 |
| `OptiForge-<v>-oldml.jar` | 1.13.2 – 1.16.5 | 同一服务，旧 ModLauncher（2–8）形态 | Java 8 |
| `OptiForge-<v>-legacy.jar` | ≤ 1.12.2 | Forge coremod（`FMLCorePlugin` + `IClassTransformer`） | Java 8 |

真机结果（JRE 1.8.0_503，干净 `mods/`、OptiFine 在 `optiforge/`）：

| MC | Forge | OptiFine | 启动 | 进世界 | 证据 |
|---|---|---|---|---|---|
| 1.16.5 | 36.2.39 | `1.16.5 HD_U_G8` | 是 | 待回归 | 3319 条 `[OptiFine]`、0 崩溃；资源重载阶段有卡顿待修 |
| 1.15.2 | 31.2.57 | `1.15.2 HD_U_G6` | 是 | 是 | 服务器 `Dev joined the game`、0 崩溃 |
| 1.14.4 | 28.2.26 | `1.14.4 HD_U_G5` | 是 | 是 | 同上 |
| 1.13.2 | 25.0.219 | `1.13.2 HD_U_G5` | 是 | 否（握手） | 标题界面、0 崩溃；该线 FML 无 `displayTest`，客户端多出的 mod 被服务器拒 |
| 1.12.2 | 14.23.5.2860 | `1.12.2 HD_U_G5` | 是 | 是 | `OptiFine_1.12.2_HD_U_G5`、1669 条 `[OptiFine]`、0 崩溃、服务器 `Dev joined the game` |

各线关键测量（本轮真机/离线核对）：

- **1.14.4–1.16.5**：运行时是"官方类名 + `func_`/`field_` 成员名"，OptiFine 的 `patch/srg` 负载正好匹配，
  不需要重映射；基包是**原版** `versions/<mc>/<mc>.jar`。1.16.5 = 311 补丁类/560 自有类，
  1.15.2 = 299/517，1.14.4 = 246/466。
- **1.13.2**：另一种世代——补丁是扁平混淆布局（`patch/<obf>.class.xdelta`，233 个），自有类在
  `net/optifine/` 根下且引用混淆名，必须做**混淆名→运行时名**桥（新增 `ObfNamespaceRemap`：
  4027 类 / 14542 字段 / 26093 方法，实测重映射 26987 处成员引用）。自有类的匿名类必须先把
  自身 super/接口登记进层级再解析，否则 `TextureUtils$1.func_195410_a` 会留成 obf 名 → `AbstractMethodError`。
- **1.12.2**：launchwrapper 世界，OptiFine 负载是扁平布局、目标就是原版混淆 jar（248/248 MD5 全中）；
  自有类里有 2 个在 **jar 根**（`Config.class`、`awu$Builder.class`），必须原样落盘，否则
  `net.optifine.CrashReporter` 引用裸 `Config` 时 `NoClassDefFoundError`。
- **AT 重放**：旧线必须只读**本线**的 AT 配置。早先读了共享 rig 里所有 Forge 版本的配置
  （14856 条/29 个文件），把 1.16.5 的 `ModelBakery.field_177606_o` 从 public 收窄成 protected，
  直接 `IllegalAccessError`；只读本线（329/1→18 类）后干净。类级通配（`protected ... IngameGui *`）
  也必须当成"整类放宽"，否则 `ForgeIngameGui` 访问 `field_73839_d` 会 `IllegalAccessError`。
- **资源载荷**：OptiFine 请求的 `minecraft:optifine/ctm/**` 纹理来自 `patch/assets/**.xdelta`，
  要用本线的 `client-<mc>-extra.jar` 解出来（1.13.2 815 个、1.14–1.16 各 1621 个）再 stage。
- **启动器**：旧格式 profile（1.12.2）没有 `arguments.jvm`，必须自己补 `-cp` 与 `-Djava.library.path`；
  游戏参数要从 **profile 的 `minecraftArguments`** 读（`--tweakClass FMLTweaker` 在那里），只读 parent 的会
  退化成 `VanillaTweaker`，随后 `ClassNotFoundException: net.minecraft.client.Minecraft`。
- **`@MCVersion`**：FML 1.12.2 会拒绝 `[1.8,1.12.2]`（"It will be ignored"），coremod 不带该注解即可。

光影实测见 [docs/SHADERS.md](SHADERS.md)：Modrinth 三个高下载量包（Complementary Reimagined 72.2M、
BSL 31.6M、MakeUp Ultra Fast 14.1M）在 1.21.8 + OptiFine `J6_pre13` 上分别编译 27/26/25 个 GL program、
0 错误、0 崩溃；1.21.7 的 OptiFine 构建自身会跳过 shaderpack（`Shaders.loadShaderPack` 里无条件 `ifne`）。

### 0.15.1：旧版本线的资源策略与回归

- `-Doptiforge.assets=none|staged`（默认 `none`）：`staged` 才把 `patch/assets/**.xdelta` 解成真正的纹理
  并 stage。1.13–1.16 上 `staged` 会让 OptiFine 首次编译默认 CTM（实测 1.16.5 约 245 s），`none` 回到
  "缺纹理警告但不卡"的旧行为。另：`staged` 产物与官方 mod 形态的 OptiFine jar 逐字节一致（1732/1732 文件）。
- 1.16.5 真机：默认设置下资源重载正常完成，3319 条 `[OptiFine]`、0 崩溃；rig 上 `--server` 未触发自动连接，
  进世界待补测。
- 1.13.2 真机：启动到标题界面、0 崩溃；`assets=none` 时 FML 会因缺纹理弹错误页并断开，`staged` 时卡在
  OptiFine 编译默认 CTM，两条路都还没进世界。
- 1.13.2 的握手不是"服务器缺 mod"的问题：Forge 25 的握手只比较网络通道（`NetworkRegistry.validateServerChannels`），
  我们生成的 `@Mod` 不注册通道，所以 mod 列表不影响连接。

### 0.15.2：阶段 3 再往下（1.8.9）与阶段 2 收尾记录

- **1.8.9 / Forge 11.15.1.2318 / OptiFine `1.8.9 HD_U_M5`**：启动 + 进服务器世界，3316 条 `[OptiFine]`、
  0 崩溃。它的 OptiFine 负载和 1.12.2 同一形态（扁平 `patch/*.class.xdelta` 218 个 + jar 根 `Config.class`
  + `net/optifine/**` 408），所以同一个 coremod 产物直接可用；rig 侧只要把 Forge 1.8.9 的客户端库补齐
  （`asm-all 5.0.3`、`lzma 0.0.1`、`trove4j 3.0.3`、`vecmath 1.5.2`、`log4j 2.0-beta9`、**guava 18.0**——
  guava 21 会缺 `Objects.firstNonNull`）。
- 1.9x–1.11x 未测，但形态与 1.8.9/1.12.2 相同，预期同一产物可用。
- 阶段 2 的两处未闭环：1.16.5 在 rig 上 `--server` 未触发自动连接（启动与 OptiFine 均正常）；
  1.13.2 连服务器时停在 Connecting（客户端 30 s 后被服务端记录为 Disconnected），启动与 OptiFine 正常。

### 0.15.2 收尾：1.16.5 / 1.13.2 的连接问题已归因（不是 OptiForge）

对照实验（同一 rig、同一服务器、`mods/` **完全清空**，只跑纯 Forge）：

- **1.16.5**（Forge 36.2.39）：`--server 127.0.0.1 --port 25601` → 客户端日志里 `Connecting to` 计数 0、
  服务器端无登录记录。装回 OptiForge 后行为一致 → 属于 Forge 1.16.5 客户端在 rig 启动参数下的自动连接限制。
- **1.13.2**（Forge 25.0.219）：纯 Forge 也会 `Connecting to ...` 之后停在连接界面、服务器端 30 s 后
  记为 `lost connection: Disconnected`，与装 OptiForge 时完全相同 → 同一环境问题。

因此阶段 2 的可验证结论是：**四条线（1.13.2 / 1.14.4 / 1.15.2 / 1.16.5）都能在 Java 8 上启动并接管 OptiFine，
0 崩溃**；其中 1.14.4 与 1.15.2 进服务器世界成功，1.16.5 与 1.13.2 因 rig 环境限制无法复现自动连接，
但对照实验排除了 OptiForge 的嫌疑。

### 0.16.0：更老版本线（1.7.10–1.11.2）、`assets` 默认改 staged、G9 重编号结论

- **1.9.4 / 1.10.2 / 1.11.2 真机通过**：都是启动 + 进服务器世界（`serverSawJoin=2`）、3314–3315 条 `[OptiFine]`、
  0 崩溃，用的还是同一个 `-legacy.jar`（1.8.9 起就无需改动）。
- **1.7.10 单独产物**：它的 FML 在 `cpw.mods.fml.*`（`net/minecraftforge/fml` 一个类都没有），所以插件类必须实现
  `cpw.mods.fml.relauncher.IFMLLoadingPlugin`，另出 `OptiForge-<v>-legacy17.jar`；离线 probe 全绿
  （87 补丁 / md5 87 OK / 225 自有类 / drift 13）。真机没跑通是 rig 自身的 Forge 1.7.10 profile 在 launchwrapper
  阶段就 `ConcurrentModificationException`（**清空 mods 一样崩**），不是 OptiForge。
- **`-Doptiforge.assets` 默认改为 `staged`**：不再默认缺 CTM 纹理；`none` 作为慢机器/不用 CTM 的回退。
- **1.17.1 `HD_U_G9` 的新结论**：新增 `ObfNamespaceRemap` 式的 SRG 重编号表
  （`data/mappings/1.17.1-srg-renumber.tsv`，332 行，默认启用，H1 会自动跳过），G9 现在能加载 OptiFine、
  通过 CrashReport 路径（`m_300462_ → m_143519_`），但最后仍死在
  `SurfaceBuilder.<clinit>`：`NullPointerException: Material.m_76339_()`。这说明 G9 是对**发布前**的 1.17.1
  源码打的补丁（行为差异，不只是编号），重编号救不回来 —— 保持"G9 不支持、用 H1"的结论。

### 0.16.1：修 1.17–1.19 的 AT 回归

- 现象：1.17.1 + H1 启动即崩 `IllegalAccessError: ForgeRenderTypes$CustomizableTextureState -> RenderStateShard.f_110131_ (private)`。
- 根因：AT 配置**不在模块路径带的那个 jar 里**。1.17.1-37.0.103 的模块路径是
  `forge-1.17.1-37.0.103-client.jar`，而 `META-INF/accesstransformer.cfg` 只在同目录的
  `forge-1.17.1-37.0.103-universal.jar` 里；"只读本线配置"的改动因此读到了 0 个文件。
- 修法：AT 候选集合把**每个启动 jar 的同目录 jar** 也加进来（`.getParent()` 扫描），
  并在 rig 这类非标准布局下用 `-Doptiforge.libraries=<libraries>` 兜底。
- 验证：1.17.1 + H1 重新 480 条授权 / 37 个类重放 AT、0 崩溃；
  `-Doptiforge.assets` 默认 staged 下 1.15.2 也正常（1621 个载荷资产、atlas 完成、0 崩溃）。

### 0.16.2：选错 jar / 选错 Java 的自检

- 新增 `JarGuide`（共享、Java 8 干净）：读 `java.specification.version` 与 MC 版本，判断"这个产物是不是本线的"，
  不匹配就打 `[OptiForge] WARNING: ...` 并写进 diagnose。
- 主产物（jdk17）在 `onLoad` 检查；`-oldml` 在 `onLoad` 检查；`-legacy`/`-legacy17` 在 coremod `injectData` 开头检查
  （后者写 `optiforge/diagnose-legacy.txt`）。
- 实测：1.15.2 上故意用 Java 17 → 打出
  `WARNING: this oldml artifact targets Java 8 and the runtime is Java 17; Forge for 1.13-1.16 is only supported on Java 8 ...`；
  正确组合（1.15.2 + Java 8 + `-oldml`）→ **0 条 WARNING**，启动正常。

### 0.16.3：首启提示 + 官方启动器测试包

- **staged 首启提示**：第一次用某个 OptiFine jar 启动、需要解纹理载荷时，控制台会先打
  `[OptiForge] first launch with this OptiFine jar: staging its CTM texture payloads now; on 1.13-1.16 the first resource reload can take a few minutes (cached afterwards). -Doptiforge.assets=none skips staging ...`
  并写进 `optiforge/diagnose.txt`，避免用户以为客户端卡死。
- 新增 `tools/install-official-test.ps1`：把 1.13.2 / 1.16.5 / 1.7.10 / 1.20.1 四条件装进官方启动器
  （版本 profile + 依赖库 + 各自独立的 gameDir + 对应产物 + OptiFine），并写入 4 个启动器档案
  `optiforge-test-<mc>`；`launcher_profiles.json` 会先备份成 `.optiforge-backup`。

### 1.0.0：接口冻结与状态说明

1.0.0 冻结以下内容（SemVer 语义下的稳定性承诺）：

- 产物命名：`OptiForge-<版本>.jar`（1.17+）、`-oldml`（1.13.2–1.16.5）、`-legacy`（1.8.9–1.12.2）、
  `-legacy17`（≤1.7.10）；生成物 `OptiForge-<版本>-classes.jar`（1.17+）与 `OptiForge-<版本>-optifine.jar`（旧线）。
- 目录约定：OptiFine jar 放 `<game>/optiforge/`（不放 `mods/`），产物放 `mods/`。
- modId `optiforge`、displayName `OptiForge`、MPL 2.0、credits `OptiFine by sp614x`、图标。
- 配置项：`-Doptiforge.optifine`、`-Doptiforge.vanilla`、`-Doptiforge.libraries`、`-Doptiforge.assets`、
  `-Doptiforge.renumber`、`-Doptiforge.skipClasses`、`-Doptiforge.deferVote`。
- 打包缓存位置 `<game>/optiforge/pack/<key>/` 与版本号递增策略（PACK_VERSION 变更即失效重建）。

状态（详见 README「1.0.0 的支持状态与已知限制」）：

- 已进世界验证 24 条线：1.8.9/1.9.4/1.10.2/1.11.2/1.12.2/1.14.4/1.15.2/1.17.1/1.18/1.18.1/1.18.2/
  1.19/1.19.1/1.19.2/1.19.3/1.19.4/1.20.1/1.20.6/1.21/1.21.1/1.21.6–1.21.11/26.1.2/26.2。
- 实验性：1.16.5（`ClientWorld.getPartEntities` NPE）、1.13.2（`RenderChunkCache` NPE）——都是
  "OptiFine 补丁类覆盖了 Forge binpatch 过的类，成员级合并够不着方法体"这一个根因，1.1.0 做方法体级合并。
- 仅离线验证：1.7.10（真机死 Forge 1.7.10 自身的 launchwrapper CME）。
- 不支持：OptiFine 1.17.1 G9（映射世代）、1.20.2（OptiFine 与 Forge 50 的 `ForgeGui` 冲突）。

### 1.1.0 进行中：1.16.5 / 1.13.2 进世界崩溃的定位

已做的验证（本轮）：

- 1.16.5 在 rig 里用 `--server 127.0.0.1` 复现过一次进世界崩溃
  （`NPE at ClientWorld.getPartEntities`，2026-10-23 21:53），之后几次同参数却不再自动连接，
  说明 1.16.5 的 `--server` 自动连接在本环境不稳定，不能作为可重复的回归环境。
- 直接反汇编我们**实际发出**的 `ClientWorld`：构造器里确实有
  `putfield field_217429_b`（字节码偏移 23），字段也声明为 `private final Int2ObjectMap`，
  所以"我们发的字节少了初始化"这个假设被否定；`func_217416_b()` 就是
  `return this.field_217429_b.values()`，运行时该字段为 null 说明**实例不是由这份构造器创建的**，
  或存在第二个类定义路径，需要运行时证据。
- 新增诊断开关 `-Doptiforge.debugClass=<二进制类名>`：被服务时打印该类的大小、字段列表、
  以及每个构造器写入的字段名。已在两个测试 profile 的 `arguments.jvm` 里预置：
  - `OptiForge-1.16.5` → `net.minecraft.client.world.ClientWorld`
  - `OptiForge-1.13.2` → `net.minecraft.client.renderer.chunk.RenderChunkCache`

下一步（需要一次真机进世界）：真机崩溃时 `logs/latest.log` 里会出现
`[OptiForge] debug <class> prepared=...B fields=... | ctors=... writes[...]`，
据此判断是"我们发的字节有问题"还是"存在另一条构造路径"，再决定是补方法体级合并还是修构造。

方法体级合并（1.1.0 的正式目标）暂未动手：在拿到这条运行时证据前改合并逻辑，属于盲改。

### 1.0.1：图标底板改为透明

用户要求"其他地方改成透明"：保留灰黑 (#2B2B2B) 的 OF 字形，去掉浅灰 (#ECECEC) 方形底板。

做法（Pillow，源图仍是桌面 `icon.png` 128×128）：

- 从源图 alpha 取字形（bbox 19,38–109,86），按现有 512 图标的几何放大到 368×196 并落在 (72,156)，
  只放大 alpha 通道、颜色统一刷成 #2B2B2B，避免缩放产生彩边；
- 画布 512×512 全透明，`alpha_composite` 贴字形；资源用的 128×128 由 512 用 LANCZOS 缩下来；
- 校验：四角 alpha=0（原来四角是 #ECECEC 不透明），洋红底合成后只有 OF 字形挡住背景。

影响：jar 内 `optiforge_icon.png` 与 README 顶部图都变成透明底；1.17+ 产物的 `logoFile` 不变。

### 1.0.1 附加：CurseForge 上架材料

- 核对产物不含 OptiFine：四份 jar 里 `net/optifine/**` 与 `assets/**` 都是 0 条目，只带三份映射表
  （Mojang 官方映射派生、Forge maven 的 mcp_config、1.17.1 纯数字编号对照）。
- 新增 `dist/`：四份 jar、`icon-512.png`、`curseforge-description.md`（英/中要点齐备）、
  四个 changelog（1.17-26 / 1.14-1.16 / 1.8-1.12 / 1.7.10）。
- 新增 `docs/CURSEFORGE.md`：项目创建、每个文件勾选的游戏版本（只勾已实测进世界的）、
  合规声明、上架后维护建议。

### 1.0.3：CurseForge 文件修正 + 26.2 K2_pre5 的定位结论

**打包修正（用户可见）**

- 1.0.2 的 31 个文件在注入 `optiforge/target-mc.txt` 时被 .NET 的 `ZipArchive` Update 模式写坏
  （Forge 报 `ZipException: invalid entry size`）。改为由 `tools/inject-target-marker.py` 逐条重写后，
  31 个文件全部可读，且 SHA-256 两两不同。
- `tools/check-jars.py` 逐个条目读取做完整性校验，`tools/make-cf-bundle.ps1` 生成 31 个 per-MC 文件
  （命名 `OptiForge-Reforged-<版本>+mc<MC>.jar`，与 OptiFabric Reforged 一致）。

**OptiFine 26.2 HD_U_K2_pre5（本轮实测）**

结论：**pre5 本身没问题，卡在我们选的"基准 jar"上**。

- 现象：`prepare()` 里 ASM 抛裸 `IllegalArgumentException`；抓到的补丁产物用 `javap` 读会报
  `Bad tag (99) at index (11)` —— 说明 xdelta 打出来的类本身是坏的。
- 用 `tools/PatchProbe.java` 离线对照同一个类（`com/mojang/blaze3d/opengl/GlDebug`）：
  - 以原版 `26.2.jar` 为输入 → 11659 字节，md5 `4ed284…f612`，与负载记录的 md5 **完全一致**，`javap` 可读；
  - 以 Forge 的 `forge-26.2-65.1.5-client.jar`（binpatch 过的类）为输入 → md5 `0ad660…`，字节损坏。
- 因此 26.x 必须以**原版 client jar** 为基准。实测：加 `-Doptiforge.vanilla=<.minecraft/versions/26.2/26.2.jar>`
  后，26.2 + pre5 正常启动，日志 198–206 条 `[OptiFine]`、`patched 571 classes, 0 failure(s)`、0 崩溃报告。
- 为什么不能直接改成"原版优先"：1.17–1.21 各线必须用 Forge 的 client jar 作为基准，才能保留该版本线的
  access transformer（实测 1.21.8 换成原版基准后 `RenderPipelines.GUI_TEXTURED_SNIPPET` 仍是 private，
  Forge 侧 `ForgeRenderTypes` 立刻 `IllegalAccessError`）。两条线需要相反的基准，自动判别尚未完成，
  本轮先保留历史行为，并把 `-Doptiforge.vanilla` 作为 26.x 的可用办法写进文档。

**下一步（1.1.0 候选）**：让基准选择按"补丁产物是否可读"判定，并在用原版基准时补做一次
"AT + binpatch 增量合并"到被替换的类上；或者反过来，为 26.x 单独保留一份 binpatch 前的 vanilla 基准缓存。

### 1.0.3 追加调查：26.2/1.21.8 的基准 jar 结论（未发布改动）

**已确证**

- 26.2 + `K2_pre5` 可以正常跑：以**原版** `versions/26.2/26.2.jar` 为基准时，
  日志 198–214 条 `[OptiFine]`、`patched 571 classes, 0 failure(s)`、0 崩溃报告（两次独立复现）。
- 旧的 `diagnose.txt`（0.14.0，1.21.8 正常工作那次）记录的是
  `base 1.21.8-forge-58.1.26.jar` —— 即**启动器 profile 里的版本 jar**
  （`versions/<versionId>/<versionId>.jar`），既不是 Forge 的 `-client.jar`，也不是纯原版 jar。
  当前 `findBaseJar` 只找 `forge-<tag>-client.jar` 与 `versions/<mc>/<mc>.jar`，**漏掉了这个候选**，
  这是后来各版本线"用错基准"的根源。
- 26.x 必须用原版 jar：把补丁打到 Forge binpatch 过的类上会产出损坏字节
  （`javap` 报 `Bad tag (99) at index (11)`）；离线 `tools/PatchProbe.java` 对同一个类分别以
  原版/forge-client 为输入，只有原版能产出与负载记录一致的 md5。

**试过但未采用（都已回滚，避免把正常版本线弄坏）**

1. 按"补丁产物可读性"打分选基准：26.2 与 1.21.8 的可读比例无法区分（两条线都有一批类不可读）。
2. 逐类回退（主基准打坏就改用原版重打）：26.2 有效，但 1.21.8 的原版是无混淆 jar，
   `patch/srg` 的类名对不上，反而把整包打崩。
3. 仅按版本世代排序（26.x 原版优先、其余 forge-client 优先）：26.2 通过，1.21.8 仍因缺 profile jar 失败。

**下一步（下一轮第一件事）**：在 `findBaseJar` 里补上 profile jar 候选
（`versions/<--version 传入的 id>/<id>.jar`，从 `sun.java.command` 解析），顺序按世代：
26.x → 原版 jar 优先；其余 → profile jar 优先、forge-client 兜底；然后回归 4 条线（1.20.1 / 1.21.8 / 26.2 / 26.1.2）。

**新增的诊断工具（已提交）**：`tools/PatchProbe.java`（对指定类做基准对照）、
`tools/compare-optifine-payload.py`（负载期望 md5 与某个 jar 的匹配率）、
`tools/find-payload-base.py`（在整棵目录里找与负载匹配的 jar）、`tools/check-jars.py`（jar 完整性）。

### 1.0.4：基准 jar 选择修正（26.2 K2_pre5 现在自动可用）

三处修正，全部有实测对照：

1. **补上启动器 profile jar 候选**（`versions/<--version>/<id>.jar`）。1.17–1.21 的正确基准就是它
   （旧的成功记录里写着 `base 1.21.8-forge-58.1.26.jar`），而此前的发现逻辑只看 `forge-*-client.jar`
   与 `versions/<mc>/<mc>.jar`，恰好漏掉它。
2. **按世代排序**：26.x 用无混淆的原版 jar（Forge binpatch 过的类会让补丁产物结构性损坏，
   `javap` 报 `Bad tag (99)`）；其余版本线用 profile jar → forge-client → 原版 依次兜底。
   同时去掉会误拒 profile/forge jar 的“负载 md5 必须匹配”门槛。
3. **映射表回退 + AT 注释名匹配**：
   - `index.txt` 里有两个条目时，"唯一表"回退不生效，1.21.8 曾因此拿不到映射表
     （`mapping table: none available for 1.21.8`）→ 改为前缀匹配（1.21.8 → 1.21 表），26.x 不用表；
   - 随包映射表缺少新字段（如 `f_379621_`），但 Forge 的 AT 配置把可读名写在注释里
     （`public ... RenderPipelines f_379621_ # GUI_TEXTURED_SNIPPET`）→ AT 授权现在同时按注释名匹配，
     否则 `ForgeRenderTypes$Internal` 会 `IllegalAccessError`。

实测（每项都进到标题界面并保持 0 崩溃报告）：

| 版本 | 基准 jar | OptiFine 日志 | 结果 |
|---|---|---|---|
| 26.2 + `K2_pre5` | `26.2.jar`（原版，自动选中） | 198–206 条 | **0 崩溃** |
| 1.21.8 | `1.21.8-forge-58.1.26.jar`（profile jar） | 238 条 | 0 崩溃，AT 重放到 35 个类 |
| 1.20.1 | `1.20.1-forge-47.4.20.jar` | 118 条 | 0 崩溃，AT 重放到 40 个类 |

`-Doptiforge.vanilla` 仍然保留（可用于强制指定基准），但 26.x 不再需要它。

### 1.0.4 之后的 1.16.5 / 1.13.2 现状（自动验证受阻）

**能确认的**

- 1.16.5 + 1.0.4（oldml 产物）+ OptiFine `HD_U_G8`：基准 jar 现在是 **`1.16.5.jar`（原版）**，
  `patched 311 classes, 0 failure(s)`，OptiFine 正常加载（111 条 `[OptiFine]`），**无崩溃报告**。
- 从 pack 缓存反汇编我们实际发出的 `ClientWorld`：46118 字节，构造器里 `putfield field_217429_b` 存在，
  `func_217416_b()` 与 1.16.5 原版一致——之前"进世界崩在 `getPartEntities`"的类本身是好的。
- 因此有一个合理推断：那两次崩溃来自**基准 jar 选错**（当时用 Forge 的 binpatch 类作为基准，
  打出的字节虽能加载但语义已偏），1.0.4 改用原版基准后可能已经顺带修好。

**受阻点**

- rig 里 1.16.5/1.13.2 的 `--server` 自动连接不稳定（本次 4 次尝试全部未连接，OptiFine 加载正常、
  0 崩溃报告，但日志里没有 `Connecting to`），所以"进世界"这一步无法在自动化环境里完成。
- 结论：需要一次真机进世界验证（PCL 里 1.16.5 / 1.13.2 两个实例都已是 1.0.4）。

**如果真机仍崩**，下一步就是方法体级合并：把 Forge binpatch 在构造器/方法体里的改动合并进
OptiFine 补丁后的类（1.1.0 的既定目标），不再是基准问题。

### 26.x 进世界验证（本轮，自动化）

用 Forge 专用服务器 + `--quickPlayMultiplayer` 成功进世界（1.16.5/1.13.2 不支持这个参数，故仍需手动）：

| 版本 | OptiFine | 客户端日志 | 服务端 | 崩溃 |
|---|---|---|---|---|
| **26.2** | `HD_U_K2_pre5` | 214 条 `[OptiFine]`，`Connecting to 127.0.0.1, 25565` | `Dev joined the game`，停留约 4 分钟后正常断开 | 0 |
| **26.1.2** | `HD_U_K1_pre2` | 197 条 `[OptiFine]`，`Connecting to 127.0.0.1, 25565` | `Dev joined the game`，停留约 3.5 分钟后正常断开 | 0 |

对应基准：26.2 → `26.2.jar`（原版，自动选中，571 类补丁 0 失败）；26.1.2 → `26.1.2.jar`（566 类 0 失败）。

这条验证也说明 1.0.4 的基准选择修正对 26.x 是端到端有效的，不只是"能启动"。

### 1.0.5：OptiFine 26.3（K3_pre1）支持

**OptiFine 26.3 已发布**：`preview_OptiFine_26.3_HD_U_K3_pre1.jar`（官网 Forge 一栏仍标 N/A），
Forge 侧最新为 `26.3-66.1.9`。本地已装好 26.3 客户端与服务端，并补齐了 26.3 所需的原版库
（新增 `tools/fetch-mc-libraries.ps1`，因为 rig 只有旧版本线的库；脚本用 `Invoke-WebRequest` 而非逐次 curl，
后者在 120 个文件时会触发 harness 的进程创建限制）。

**26.3 的崩溃与修复（本轮核心）**

- 现象：pack 能建好（579 个类补丁 0 失败），OptiFine 也开始加载，但第一次资源重载就崩：
  `UnsupportedOperationException at jdk.nio.zipfs.ZipPath.toFile` ← `net.optifine.util.ResUtils.collectFiles`。
- 原因：26.3 的 OptiFine 会把每个资源包的根 `Path` 转成 `File`；mod 资源包是 jar（ZipPath），`toFile()` 必然抛异常。
- 修法（两处，都必须是 own class 才生效）：
  1. `ResUtils` 里每个 `Path.toFile()` 调用改为 `CompatFixes.toFileOrNull(Path)`：非默认文件系统返回 null，
     而该方法本身对 null 已有"这个包没东西"的分支，因此不再抛异常（zip 根会被跳过）。
  2. `CompatFixes` 新增 `applyToOwnClass`，并接到 `writeOwnClasses` 的写盘路径上——之前 compat pass 只跑
     游戏类，OptiFine 自有类（staged 到 `-classes.jar`）从未被修复过。命名要用剥掉前缀后的相对路径
     （`srg/net/optifine/...` → `net.optifine...`），否则钩子匹配不到。

**实测（26.3）**

| 步骤 | 结果 |
|---|---|
| 启动（Forge 66.1.9、Java 25、OptiFine K3_pre1） | 405 行日志、222 条 `[OptiFine]`、**0 崩溃** |
| bind 基准 jar | `26.3.jar`（原版，自动选中）、`mapping table: not applicable`、`patched 579 classes, 0 failure(s)` |
| 进世界（`--quickPlayMultiplayer` 连 26.3 专用服） | 客户端 `Connecting to 127.0.0.1, 25566`；服务端 `Dev joined the game`，停留约 3.7 分钟、0 崩溃 |

**发布内容**：四份产物升级到 1.0.5；逐版本文件 32 个（新增 `+mc26.3`，Forge 66.1.9、OptiFine K3_pre1、Java 25），
全部可读且 SHA-256 互不相同；矩阵补 `26.3 / K3_pre1 / Forge N/A` 一行。

### 测试客户端：26.3-Forge-pretest（官方启动器）

已安装到 `C:\Users\kynar\AppData\Roaming\.minecraft\versions\26.3-Forge-pretest`：

- `26.3-Forge-pretest.json`：Forge 26.3-66.1.9 profile，`id=26.3-Forge-pretest`、`inheritsFrom=26.3`、`javaVersion=25`
- `mods\OptiForge-Reforged-1.0.5+mc26.3.jar`
- `optiforge\preview_OptiFine_26.3_HD_U_K3_pre1.jar`
- 启动器档案 `optiforge-test-26.3`：`gameDir` 指到该版本目录，`javaDir` 指到 `build\jdk25\bin\javaw.exe`
- Forge 的库（client jar 没有下载 URL，必须本地复制）与 26.3 原版库都已补齐，缺库 0

**顺带修掉的真实缺陷**：自定义命名的档案（`26.3-Forge-pretest`）无法解析出版本，日志
`could not read the Minecraft/Forge versions from sun.java.command`，导致找不到基准 jar。现在
`RuntimeInfo` 会读取版本 json 的 `inheritsFrom` 与 `net.minecraftforge:forge:<mc>-<forge>` 坐标，查找位置覆盖
`--gameDir`、其父/祖父目录、`versions/<id>/` 以及 `%APPDATA%\.minecraft`。离线探针两种布局均得
`mc=26.3 forge=66.1.9`。

实测：从官方启动器目录布局启动（版本目录当 gameDir）→ `Minecraft: 26.3 / Forge: 66.1.9`、
`base jar: 26.3.jar`、381 行日志、222 条 `[OptiFine]`、**0 崩溃**。

新增 `tools/install-official-263.ps1` 负责这套安装（可换 `-Version` 重装）。

### 1.0.6：26.x 的 Java 版本提示（针对 PCL 用 Java 27 的原生崩溃）

用户用 PCL 启动 `26.3-Forge-pretest` 时报错，实际是 **JVM 原生崩溃**（不是 Java 异常）：

```
EXCEPTION_ACCESS_VIOLATION at StubRoutines::jbyte_disjoint_arraycopy_stub
JRE version: Java 27.0+35      UseZGC=true      UseCompactObjectHeaders=true
```

游戏在 Java 27 上能启动、进了单人世界，约 4 分钟后在 Worker 线程的原生内存拷贝里崩掉；
用项目自带的 JDK 25 跑同样的客户端 3.7 分钟无异常。MC 26.3 官方要求 Java 25。

修改：`JarGuide` 增加一条检查——26.x 上运行时不等于 Java 25 时打印明确告警
（已用 Java 27 离线探针验证会输出）。

排查结论也写在这里：这类 `hs_err_pid*.log` 与 OptiForge/OptiFine 无关，直接换 Java 25
并去掉 `-XX:+UseZGC -XX:+UseCompactObjectHeaders` 即可。

### 1.0.7：修正 26.x 的 Java 告警措辞（用户质疑 Java 向前兼容）

用户指出"Java 不是有向前的兼容性吗"，核对属实：**Java 27 能正常运行 26.3**。实测对照（同一客户端、同一世界）：

| 配置 | 结果 |
|---|---|
| Java 27，无实验参数 | 进世界，229 条 `[OptiFine]`，0 崩溃报告，0 hs_err |
| Java 27 + `-XX:+UseZGC -XX:+UseCompactObjectHeaders` | 进世界，253 条 `[OptiFine]`，0 崩溃报告，0 hs_err（4.5 分钟内未复现） |

用户那次 `hs_err_pid8020.log` 的崩溃是 JVM 内部错误
（`EXCEPTION_ACCESS_VIOLATION at StubRoutines::jbyte_disjoint_arraycopy_stub`，发生在 Worker 线程做数组拷贝时），
参数含 `-Xmx6144m -XX:+UseZGC -XX:+UseCompactObjectHeaders`；这两个都是实验特性，属于 JVM 自身缺陷而非版本不兼容，
且是概率性的（本次未能复现）。

结论：26.x 官方目标是 Java 25（原版 json 的 `javaVersion.component = java-runtime-epsilon`），但更高版本通常也能用。
告警从"必须换 25"改成"官方目标是 25；更高版本可用；若出现 hs_err 崩溃，先去掉实验参数或换 25"。

### 1.1.0：版本号重新归类（SemVer 修正）

用户指出"为什么版本号不是 1.1.0"——确实是我归类错了。按 SemVer：

- **1.0.4** 的基准 jar 按世代选择、**1.0.5** 的 OptiFine 26.3 支持 + own-class compat 层、
  1.0.5 的自定义档案版本解析，都是**新增能力**（新 MC 版本线、新的兼容机制），应记 minor；
- 1.0.1/1.0.3/1.0.6/1.0.7 属于修复（图标、zip 打包、提示措辞），记 patch 合适。

处理：把 1.0.4–1.0.7 的内容合并成 **1.1.0** 发布；描述里把
"Fixed in 1.0.4/1.0.5" 改成 "Base jar selection (1.1.0)" / "26.3 support (1.1.0)"，
方法体级合并的目标改成"后续版本"。旧的 1.0.4–1.0.7 标签保留（已发布、可回退），不再追加内容。

### 1.1.1：修掉"OptiFine 视频设置按钮没反应"的真正原因（残留的 staged jar）

用户报告 26.3 上视频设置里的 Quick Info / Details / Quality / Animations / Performance / Vanilla / Other / Done
点了没反应。逐层检查后（`IGuiScreenOF.mouseClicked` 是 interface default、`Screen`/`ForgeScreen`/`OptionsSubScreen`
都没有覆盖它、26.2 与 26.3 的该方法字节一致、按钮确实通过 `addRenderableWidget` 进 children），点击链路本身是通的；
加探针后发现 `gui-debug.txt` 根本没生成——但探针确实编进了 `IGuiScreenOF`。

真正原因：实例的 `mods/` 里同时躺着**旧版本生成的 staged jar**（`OptiForge-1.0.6-classes.jar`）和当前版本，
OptiFine 的自有 GUI/渲染类来自旧 jar，而被补丁的游戏类来自新 pack，两半对不上 → 界面能显示、点击无效。
清理 mods/ 里的旧 staged jar 并让 pack 重建后，问题消失。

修法（工具自己清理，不再依赖用户）：`writeLibraryMod` 在写新 staged jar 时，删除 `mods/OptiForge-*-classes.jar`
中除当前目标外的所有文件，并在 `diagnose.txt` 里记录。

顺带保留的调试设施：`optiforge/debug-gui.txt` 存在（或 `-Doptiforge.debugGui=true`）时，
`IGuiScreenOF.mouseClicked` 会被插入探针，每次点击写一行到 `optiforge/gui-debug.txt`——因为 PCL 不把 mod 的
stdout 写进 `latest.log`，文件是可靠通道。

### 1.2.0：版本号按 SemVer 重新归类（并把命名语义写清楚）

用户追问"为什么版本不按 SemVer"，核对后：

| 问题 | 结论 |
|---|---|
| 1.1.1 里带了新能力（GUI 点击探针 + 文件触发） | 按 SemVer 应记 **minor** → 改发 **1.2.0**，1.1.1 标签保留但被取代 |
| `-oldml` / `-legacy` / `-legacy17` | 严格按 SemVer 它们会被解析成**预发布版**（低于 1.2.0）。正确写法应是 `+oldml` 构建元数据，但产物名自 1.0.0 起冻结，改名属破坏性变更 → 本次只修语义说明，改名留给 major |
| 1.0.4–1.0.7 与 1.1.0 内容相同 | 历史重复版本；删除是破坏性的，保留并在此说明（1.1.0 起为唯一内容口径） |
| CurseForge 文件 `+mc26.3` | 符合 SemVer：`+` 是构建元数据、不参与优先级，32 个文件共享同一代码版本 |

README 增补"关于版本号与文件名（SemVer）"小节，明确变体标记不是预发布、以及逐版本文件用构建元数据。

### 1.3.0：给产物加 Forge mod 元数据（解决 CurseForge 的 failed processing）

CurseForge 对 `OptiForge-Reforged-1.2.0-mc26.3.jar` 报
"The file failed processing, this could be caused due to obfuscated code or corrupt files" 并转人工审核。

先排除了"文件真的坏"：自写的严格校验（每个条目的声明大小、CRC、class 魔数）全部通过，
`check-jars.py` / Java 读取也正常。真正的问题是产物里**没有任何 mod 元数据**——只有 `META-INF/MANIFEST.MF`、
ModLauncher 的 service 文件和 `optiforge/` 目录；对 CF 的 client-mod processor 来说无法识别成 mod，
再叠加一个 1.9 MB 的映射表数据文件，就落进了"疑似混淆/损坏"的判定。

修法：四份产物都带上正规元数据

- `OptiForge-<ver>.jar`、`-oldml`：`META-INF/mods.toml`（modId `optiforge`、displayName、logoFile、依赖 forge/minecraft）
- `-legacy`、`-legacy17`：`mcmod.info`（Forge ≤1.12.2 读这个，CF 也认）

**不影响装载**：产物仍声明 `ITransformationService`，Forge 继续把它当变换服务（不进 mod 发现），
所以不会和自动生成的 `OptiForge-<ver>-classes.jar` 冲突。实测：
- 26.3：221 条 `[OptiFine]`、0 崩溃
- 1.20.1（真实 `.minecraft` 布局）：118 条 `[OptiFine]`、0 崩溃、`patched 412 classes`、无 duplicate mod

32 个逐版本文件全部带元数据（已逐个校验），zip 严格校验 59 entries / 0 bad。

### 1.3.1：26.x 的 CF 文件去掉 1.89 MB 映射表（针对 CF 的 obfuscated 判定）

1.3.0 加了 `mods.toml` 后 CurseForge 仍报 "failed processing, this could be caused due to obfuscated code or
corrupt files" 并转人工审核。排查结论：jar 结构本身正常（42 个类、无嵌套 jar、严格校验全过），
最大的非代码条目是 `optiforge/mappings/1.21-srg-to-official.tsv`（1.89 MB，内容全是 `f_12345_` / `m_231_`
这类 SRG token），很容易被扫描器读成"混淆标识符"。

26.x 是完全非混淆的，运行时 `pickMapping` 直接返回 not applicable，根本不需要这张表。
处理：`make-cf-bundle.ps1` 对 26.x 文件调用 `tools/strip-mappings.py`，删除该表并把 `index.txt`
里的 `1.21` 行一并去掉（index 记的是表 id 而不是文件名，第一版脚本漏了这一步，已修）。

结果：26.1.2 / 26.2 / 26.3 的 CF 文件从 727 KB 降到 **156 KB**，其余 29 个文件不变。
实测 26.3 用瘦身后的文件：221 条 `[OptiFine]`、`patched 579 classes, 0 failure(s)`、`mapping table: not applicable`、0 崩溃。

### 1.4.0：OptiFine 26.3 HD_U_K3_pre2 支持（含 1.3.2 未发布的瘦身改动）

pre2 与 pre1 的补丁集合**完全相同**（各 2771 个 xdelta，无新增/移除），payload 对原版 26.3 jar 逐字节吻合
（抽样 `VideoSettingsScreen`、`GameRenderer` 的 md5 与 `.md5` 声明一致）。

实测（26.3-Forge-pretest，Java 25，Forge 66.1.9，专用服务器 quickPlay）：

- `OptiFine_26.3_HD_U_K3_pre2` 正常加载
- `patched 579 classes, 0 failure(s)`，own classes 765
- 进世界 `Dev joined the game`，持续约 3.3 分钟
- 437 行日志、230 条 `[OptiFine]`、**0 崩溃报告**

注意一次踩坑：换掉 `optiforge/` 里的 OptiFine jar 后**首次启动仍加载旧版本**（Forge 在 pack 重建前就完成了
mod 发现，staged classes jar 还是旧的），第二次启动才生效。以后换 OptiFine 构建需要启动两次，或先删
`mods/OptiForge-*-classes.jar`。

同步更新：matrix 的 26.3 行改为 pre2、CF 描述（中英）改为 pre2、
26.x 的 CF 文件继续去掉两张映射表（149 KB，`index.txt` 清空）。1.3.2 未发布，其改动并入本版。

### pre3 的 NeoForge 垫片：可行性结论（量化）

走通的部分（分支 `experiment/pre3-neoforge-shim`，提交 341f6ec）：
1. 缺失接口补齐（`Mob` → `ILivingEntityExtension`）
2. stage OptiFine 自带的 NeoForge API 类（61 个）
3. `PacketProcessor$ListenerAndPacket implements QueuedPacket`
4. **Forge 成员叠加**：从 `forge-26.3-66.1.9-client.jar` 把 Forge 注入的字段/方法叠回 OptiFine 补丁类
   （实测恢复 61 个类；修掉 `ClientLevel.partEntities` 的 NPE）
5. `BlockEntity.invalidateCapabilities()` 空实现

结果：pre3 能启动（310 条 `[OptiFine]`）、能进服务器，但每次渲染推进都会撞到下一个 NeoForge-only API：

    NoSuchMethodError: BlockState.shouldDisplayFluidOverlay(BlockAndLightGetter, BlockPos, FluidState)
      at FluidRenderer.tesselate

规模量化（`tools/NeoCallScan.java`，对 Forge 客户端 jar 比对补丁类的调用点）：
**1268 个 Forge 侧不存在的调用点**（含继承误报，但真实缺口仍是数百个），且不少需要语义实现而非空桩
（例如 `shouldDisplayFluidOverlay` 必须返回正确布尔值，`partEntities` 这类状态需要真实初始化）。

结论：pre3 实际上是 **NeoForge 专用构建**，在 Forge 上做兼容垫片的工作量相当于重写一层 NeoForge API 兼容层，
不是本项目的合理范围。26.3 的 Forge 侧继续钉 **pre2**。

### 最新构建追踪（2026-12-10）：26.3 pre6 仍为 NeoForge 目标

OptiFine 官方列表（optifine.net/downloads）当前最新：
- 26.3：pre1…**pre6**（pre6 本地已有，8,089,456 字节）
- 26.2：**pre5**（已支持）
- 26.1.2：**pre2**（已支持）
- 26.4：没有任何 OptiFine 构建；Forge 也还没有 26.4（index_26.4 返回 404）

pre6 与 pre3 的补丁集合几乎相同（2775 个；新增 `ThrownTridentRenderer`，移除 `AbstractDebugChart`），
仍自带 61 个 `net/neoforged/**` 类，`FluidRenderer` 补丁仍调用 NeoForge 的
`BlockState.shouldDisplayFluidOverlay`。

实验分支 `experiment/pre3-neoforge-shim`（提交 39b6aea）继续加了：
- Forge 成员叠加的初始化修复（只拼简单 `new X()`，其余置默认值，`COMPUTE_MAXS`）
- 空桩：`BlockEntity.invalidateCapabilities()`、`BlockState.isEmpty()->false`、
  `BlockState.shouldDisplayFluidOverlay()->true`

结果：pre6 能启动（244 条 `[OptiFine]`）、能进服务器，但进服后几秒内客户端停滞、连接掉线，且无崩溃报告
（语义型空桩猜错会导致挂起而不是抛异常）。结论不变：pre3+ 需要完整的 NeoForge 兼容层，Forge 侧继续用 pre2。

### OptiFine 26.3 HD_U_K3（正式版）在 Forge 上不可用

官方现已发布正式版 `OptiFine_26.3_HD_U_K3.jar`（8,097,078 字节，2783 个 xdelta，仍含 63 个 `net/neoforged/**` 类）。

实测（26.3-Forge-pretest，Forge 66.1.9，OptiForge 1.4.0，pack `patched 585 classes, 0 failure(s)`）：

    [main/FATAL] Failed to find class net/neoforged/neoforge/client/renderstate/BaseRenderState
    java.lang.ClassNotFoundException: net.neoforged.neoforge.client.renderstate.BaseRenderState

即与 pre3–pre6 同因：**K3 仍是 NeoForge 目标**。另证：K3 与 pre6 的 `FluidRenderer` 补丁结果 md5 完全相同
（3a0863b1…），两者走同一条 NeoForge API 路径。

结论：26.3 的 Forge 侧唯一可用构建仍是 **pre2**；K3 正式版的发布不改变这一点。
### CurseForge 连续四次拒收的排查记录（1.2.0 → 1.4.0）

现象：每次上传都得到同一句
"The file failed processing, this could be caused due to obfuscated code or corrupt files"，并转人工审核。

已排除的：
- 压缩包结构：严格校验（条目声明大小 / CRC / class 魔数）全部通过，57 条目 0 问题
- 缺少 mod 元数据：1.3.0 起已带 `META-INF/mods.toml`
- 大体积映射表：1.3.1 起 26.x 文件已删掉两张 `.tsv`（727 KB → 150 KB，`index.txt` 清空）
- 混淆类名：42 个类全在 `kynarain.cn.optiforge`，可读
- 对比已通过审核的 `OptiForge-Reforged-1.0.4+mc26.2.jar`（从 mediafilez CDN 下载回来核对）：
  同样是 42 个类、同样含 `OptifinePatcher` 的 `URLClassLoader`/`loadClass`，结构一致 → 内容差异不是充分条件

未能排除的：
- 26.3 + Forge 这个组合在 CF 侧的版本/加载器支持（JEI / Architectury / Cloth Config / Catalogue
  的 26.x 文件都只有 NeoForge 与 Fabric，没有 Forge；但本项目 1.0.4 的 26.2 + Forge 是通的）
- CF 侧 11 月后的自动扫描策略变化（本项目 10 月上传的文件通过审核）

下一步：按 CF 支持文档要求提交工单，附确切拒收信息与文件哈希；必要时上传 26.2 文件做对照实验，
或做一个去掉 `URLClassLoader`（改用自研 VCDIFF 解码）的版本。工单草稿见 `docs/CF-SUPPORT-TICKET.txt`。

### OptiFine 26.3 K3_pre3：判定为 NeoForge 目标，Forge 侧暂不可用

下载：pre3 = 8,084,383 字节；补丁集合 2775 个 xdelta（比 pre2 多 4、少 2），新增/替换的都是
`com/mojang/renderpearl/**`（26.3 新的渲染管线 API）。对原版 26.3 jar 的 md5 抽样校验全部吻合，
`CommandEncoderBackend`、`RenderPassBackend`、`FrameBufferAttachment` 三个新补丁的 md5 完全一致。

但在 Forge 26.3 上启动失败：

    java.lang.NoClassDefFoundError: net/neoforged/neoforge/client/pipeline/PipelineModifierStack
      at com.mojang.blaze3d.systems.RenderSystem.<clinit>

把 OptiFine 自带的 61 个 `notch/net/neoforged/**` 类补进 staged jar 后，前进到下一层错误：

    java.lang.VerifyError: Bad invokespecial instruction: interface method to invoke is not in a direct superinterface
      Location: net/minecraft/world/entity/Mob.lambda$jumpInFluid$0(net/neoforged/neoforge/fluids/FluidType)V

根因：pre3 的补丁是**按 NeoForge 运行时编译**的。它假设 NeoForge 把 `ILivingEntityExtension` 等接口注入到
`LivingEntity`/`Mob` 等游戏类上（NeoForge 自己的补丁这么做），因此补丁出来的 `Mob` 里有
`ILivingEntityExtension.super.jumpInFluid(...)` 这类 `invokespecial`，而 `Mob` 的 implements 列表里没有该接口，
字节码校验直接失败。pack 里有 32 个类引用了 `net/neoforged/**`。

pre3 的 `srg/` 下只有 766 个 `net/optifine/**` 自有类，没有 `srg/net/minecraft/.../Mob.class` 完整类，
也没有 `srg/net/neoforged/**`，即它并不自带法解决接口注入问题。

结论：pre3 面向 NeoForge 26.3；要在 Forge 上用它需要一层 NeoForge 兼容垫片（给被打补丁的类补上缺失接口 +
stage NeoForge API 类），属于新的工作量，不是换 jar 能解决。26.3 的 Forge 侧继续用 pre2（已验证进世界）。
测试客户端已回滚到 pre2。

### OptiFine 26.3 K3_pre3：NeoForge 垫片可行但有边界（1.5.0 未发布）

进展（1.5.0 分支代码，未发版）：
1. `CompatFixes` 新增「缺接口补齐」：扫描 `invokespecial` 的接口默认方法调用，把缺失接口加进类
   （pre3 上只有 `Mob` → `ILivingEntityExtension` 一处）
2. `writeOwnClasses` 把 OptiFine 自带的 61 个 `notch/net/neoforged/**` 作为自有类 stage 成 `net/neoforged/**`
3. 追加一条定点垫片：`PacketProcessor$ListenerAndPacket implements QueuedPacket`

结果：pre3 **能启动**（310 条 `[OptiFine]`、0 崩溃），也能 **进服务器**（`Dev joined the game`）。随后在渲染帧崩溃：

    NullPointerException: Cannot invoke "Int2ObjectMap.values()" because "this.partEntities" is null
      at ClientLevel.getPartEntities(ClientLevel.java:1267) -> Level.getEntities -> Minecraft.pick

`partEntities` 是 **Forge 自己的 ClientLevel** 才有的字段（multipart entity），而 26.x 上我们服务的是
基于**原版** jar 打补丁的 ClientLevel（OptiFine 的补丁），两者结构不一致，Forge 侧的初始化被覆盖掉。

结论：NeoForge 垫片这条路线可行（启动、进服都过了），但要真正可玩还差「Forge 类与 OptiFine 补丁类的结构合并」
这一层——26.x 用原版 jar 当基准正是为了避免 Forge binpatch 的坏字节，代价就是 Forge 新增字段/初始化会丢。
继续做需要评估：是按类把 Forge 的字段/初始化合并回补丁类，还是对少数关键类（ClientLevel）改用 Forge jar 打补丁并验证 md5。

当前决定：26.3 的 Forge 侧继续用 **pre2**（已验证进世界）；pre3 的探索代码留在 1.5.0（未发布），测试客户端已回滚 pre2。

### 1.5.0 实验：OptiFine 26.3 K3 在 Forge 上首次进世界（垫片）

本轮在 `experiment/pre3-neoforge-shim` 分支上修复的 NeoForge → Forge 差异：

1. **扩展接口注入**（`NeoInterfaceIndex`）：从 OptiFine jar 的 `net/neoforged/**` 接口建方法签名索引，
   补丁类里对 Forge 缺失方法的调用自动匹配到对应接口（用接口真实 default 实现，替代猜空桩）
2. 跳过 `IBlockEntityExtension`：Forge 已有 `IForgeBlockEntity`，两者 default 冲突
   （`IncompatibleClassChangeError: Conflicting default methods ... onLoad`）
3. `SpriteSource.run(ResourceManager, Output, Set)` → 加 3 参 default 转调 2 参（NeoForge 的资源过滤参数）
4. `ClientLevel` 的 Forge 版 `modelDataManager`：按名字去重时丢失（OptiFine 补丁类已有同名 NeoForge 版字段）；
   改为按 name+desc 区分，并让 `getModelDataManager()` 懒创建（`new ModelDataManager(Level)`，Forge 26.3 构造器签名）

实测（26.3-Forge-pretest，Forge 66.1.9，Java 25）：

- `OptiFine_26.3_HD_U_K3` 正常加载，242 条 `[OptiFine]`
- **进世界 3.7 分钟**（18:58:08 → 19:01:51，`Dev joined the game`）
- **0 崩溃报告**

结论：垫片路线可行。1.5.0 仍只在实验分支，main 保持 1.4.0（pre2 稳定）。

### 1.5.0：OptiFine 26.3 K3 在 Forge 上可用（NeoForge 垫片）

长期验证（26.3-Forge-pretest，Forge 66.1.9，Java 25）：
- `OptiFine_26.3_HD_U_K3`，242 条 `[OptiFine]`
- 进世界 **5.2 分钟**（21:38:25 → 21:43:38）
- **0 崩溃报告**

垫片全部自动生效（仅 26.x 且 OptiFine 补丁引用 `net/neoforged` 时）：扩展接口注入、Forge 成员叠加、
NeoForge API 类 stage、`SpriteSource.run` 三参转发、`BlockEntity.invalidateCaps`、`ClientLevel.getModelDataManager` 懒创建。

已知限制：仍是实验性兼容层，行为类方法（`isEmpty`/`shouldDisplayFluidOverlay`）用 NeoForge 接口的 default 实现代替；
长时间/复杂场景（区块卸载、传送门、粒子）可能还会暴露新的 NeoForge 独有 API。回落路径：1.4.0 + pre2 仍然可用。
