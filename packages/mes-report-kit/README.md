# 02 · 报表三件套交付引擎（report-kit）

> 报表交付从「口径靠猜、打包靠手、版本被拒」变成「口径逐条确认 → 代建环境 → 代打包 → 三点自检」。

> **In English:** A three-piece report delivery engine (jar + static HTML + field list). Every metric
> definition must carry a business sign-off and an expected row shape before generation; one incomplete
> definition blocks the whole batch. The agent bootstraps the build environment, bumps the version from the
> project build config, packages the jar, and runs a three-point self-check. Packaging is not deployment.

## 现场问题

新建一个报表看板，典型卡点有三个：
口径是口头说的，做出来数字对不上；构建环境没有，jar 打不出来；
打出来了上传平台又拒收，因为版本号没变。

## 核心设计（面试可讲）

1. **口径确认门：缺签字就不许生成。**
   每条口径必须有 `definition` / `expected_row_shape` / `confirmed_by` / `confirmed_at`；
   缺一项就 blocked，不允许「先做出来再说」。
2. **没有基准报表时，用「业务预期行形状」替代对账。**
   问不出标准答案，就问「一个工单在这道工序应该有几行」；实测行数对不上，先查过滤与组织隔离。
3. **三件套是固定契约**：`jar` + `index.html` + `字段清单.md`，形态不逐报表摇摆。
4. **环境与打包由 agent 代做，用户不碰命令行。**
   探测 java/mvn → 缺失按官方方式代建并验证 → 从现场构建配置读版本并递增 → 编译修错 → 打包 → 三点自检。
5. **打包 ≠ 部署。** 上传 / 安装 / 启用始终由人在平台侧完成。

## 三点自检（缺一即「打包未完成」）

| # | 检查 | 为什么 |
|---|---|---|
| 1 | jar 文件真实存在（非占位） | 防止编译失败后写了个空文件 |
| 2 | 本次新增/修改的类都在 jar 内 | 防止打包了旧产物 |
| 3 | 版本号大于上次上传版本 | 同版本可能被平台拒收或静默跳过 |

## 跑一下

```bash
# 样例故意包含一条不合格口径，用来演示拦截
python packages/mes-report-kit/demo.py --sample
```

```
口径门：1 条可生成 / 1 条被拦截
  ✅ yield_rate（业务-张工 @ 2026-12-01）
  ⛔ capacity 缺：expected_row_shape, confirmed_by, confirmed_at
可进入生成：否
```

退出码 1 是刻意的：**只要有一条被拦，整批就不进入生成**，避免「先做能做的」。

## 边界（诚实说明）

- 「免登录接口 + 静态目录外嵌」是特定平台实测结论，换平台须重测，不是通用承诺。
- 打包 jar 是用户授权的现场例外，不是平台官方要求；部署仍由人做。
- 无基准报表时结论标「未经基准报表核对」，不谎称对账通过。
