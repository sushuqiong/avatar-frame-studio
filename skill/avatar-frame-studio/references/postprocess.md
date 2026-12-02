# 后期精修链

脚本：`scripts/build_frames.py`。输入 `_tmp/raw/pNN/` 里 1024² 的 AI 原图，输出 `output/` 里 2048² RGBA 透明 PNG。

**核心前提**：`background="transparent"` 实测不可靠。原图常是白底或灰白棋盘格 RGB，右下角还有平台水印「AI生成 / WORKBUDDY」。透明必须由后期算出来。

## 处理顺序

```
find_raw()          取目录内 mtime 最新的原图
  ↓
soft_alpha()        三重判据抠底 + 水印清理        ← 在 1024 分辨率做，省 3/4 内存
  ↓
RGB / alpha 分离放大到 2048（LANCZOS；只锐化 RGB）
  ↓
build_ring_mask()   4× 超采样环带 mask（外圆角方 − 开窗圆角方）
  ↓
apply_mask()        把装饰裁进环带，开窗强制 alpha=0
  ↓
clean_edges()       去孤立噪点 + 中性区 alpha 硬化
  ↓
低 alpha 暖色雾边清零 / 外圈 12% 带半透明雾清零
  ↓
stroke_layer()      紧贴开窗边界的 1–3px 银白或香槟金细描边
  ↓
（TEXT_OVERLAY=False，文字层不参与渲染）
  ↓
save PNG, optimize=True
```

## 1. `soft_alpha()` 抠底

```python
chroma = np.clip((sat - 5.0) / 18.0, 0, 1)
dark   = np.clip((210.0 - bright) / 70.0, 0, 1)
a = np.maximum(chroma, dark * 0.95)
```

三重判据叠加：

1. **色度**：有颜色的装饰保留。
2. **暗度**：深色线稿保留（不能只按亮度抠，否则深蓝描边会被当背景）。
3. **背景色距**：取四角 10% 区域的高频色（量化到 8 级），取覆盖 90% 的前 2–8 个背景色，算每个像素到这些颜色的最小距离。

```python
bglike = (dist < 26) & (sat < 22)
a = np.where(bglike, a * 0.01, a)
a = np.where((bright > 240) & (sat < 10), a * 0.04, a)
```

**阈值演进**：v3 用 `dist < 42 & sat < 42`，v4 收紧到 `26 / 22`。原因是浅冰蓝 / 奶油金 / 柔粉的细装饰与棋盘格灰背景距离只有 30–40，旧阈值会把它们整片误清，样张 01 一度只剩一颗小星。

**水印清理**：右下角 `y > 90%, x > 84%` 区域内 `sat < 14` 的像素 alpha ×0.04。平台水印是中性白，落在纯背景区，按色度即可清掉，不伤彩色装饰。

## 2. 开窗：为什么弃用自适应 BFS

`find_window_box()` 会在 256 降采样图上 BFS 找中央近白连通块（`bright>224 & sat<30`），v3 用它成功解决了「固定中心方孔切掉顶部人物剪影」。

但 v4 起框体收成**细边框**后，框外白底与开窗在降采样图上连成一片，BFS 会把整片白都当成开窗，误判率极高。同时模型稳定把框顶线画在 `y≈0.28`。

因此 v4/v5 改为**统一固定开窗**：

```python
DEFAULT_BOX = (int(C*0.20), int(C*0.28), int(C*0.80), int(C*0.85))
```

上边界必须是 0.28 而不是 0.17——否则会把模型画在 0.28 的框顶线与小徽章下半部一起切掉。`find_window_box()` 保留作历史备用，不参与渲染。

## 3. `build_ring_mask()` 超采样环带

在 8192²（`CANVAS × SS=4`）画「外圆角方 255 − 开窗圆角方 0」，高斯模糊 `1.2*SS` 后缩回 2048，得到抗锯齿的环带 L mask。`ImageChops.multiply` 把抠底结果的 alpha 与 mask 相乘，开窗区强制全透明。

代价是后期链假设**模型把开窗画成标准圆角方形**。若原图画成波浪/云朵/拱形下凹，几何 mask 与原图形状错位，开窗上沿会出现毛边——这时应重出原图并强化 `REGULAR ROUNDED SQUARE`，而不是去改 mask 去迎合不规则形状。

## 4. RGB / alpha 分离放大（v5 关键修复）

```python
rgb_big = alpha_layer.convert("RGB").resize((C,C), LANCZOS)
rgb_big = rgb_big.filter(ImageFilter.UnsharpMask(*UNSHARP))   # (1.0, 120, 2)
a_big   = alpha_layer.getchannel("A").resize((C,C), LANCZOS)
alpha_layer = rgb_big.convert("RGBA"); alpha_layer.putalpha(a_big)
```

**不能对 alpha 做 UnsharpMask**：锐化 alpha 会在边缘产生亮暗振铃，放大后就是「毛边、发虚、不精致」。这是 v4 模糊问题的后期来源之一。

抠底放在 1024 完成再放大，峰值内存降为在 2048 上算的 1/4。

## 5. `clean_edges()` 去噪与硬化

AI 原图常带磨砂噪点质感和一圈外扩柔光雾，`soft_alpha()` 会把它们变成大量低 alpha 半透明像素。

```python
neutral = sat < 48
local   = BoxBlur(1) 近似的 3×3 邻域均值
isolated = neutral & (al > 0) & (local < 26)
al[isolated] = 0                       # 孤立噪点清零

t = np.clip((al - 40) / 175, 0, 1)
s = t*t*(3-2*t)*255                    # smoothstep 硬化
al = np.where(neutral, s, al)          # 只作用于中性区
```

**彩色装饰（`sat>=48`）的 alpha 完全不动**，保住浅冰蓝 / 奶油金 / 柔粉的细线。中性区（背景、雾、灰白边）的半透明中间调被推向 0 或 255，边缘变得利落。

实测效果：全图半透明中间调从 v4 降到 **0.24%–0.81%**，外圈雾 **0.0000**。

## 6. 雾边清理

两道：

```python
# 低 alpha 暖色喷溅雾边（实体装饰不受影响）
fal[(fal>0)&(fal<48)&(fbr>180)&(fsat<75)] = 0

# 外圈 12% 带内的低饱和半透明雾一律清零
ring[:m,:] = ring[-m:,:] = ring[:,:m] = ring[:,-m:] = True   # m = 0.12*C
out_mist = ring & (fal>0)&(fal<205)&(fsat<55)&(fbr>168)
fal[out_mist] = 0
```

## 7. 关闭外柔光

v4 的 `glow_layer()` 会把装饰 alpha 做高斯模糊、染成冷白、叠在框外，形成一圈柔光。配合模型自带的柔光晕，就是需求方说的「模糊、奇怪、不精致」。

v5：`GLOW_ALPHA = 0`，`build_one()` 直接 `canvas = frame`，不再 `alpha_composite(glow_layer(...))`，改用干净硬边 + 1–3px 细描边。`glow_layer()` 保留作历史函数。

## 8. 文字层

`TEXT_OVERLAY = False`，`text_layer()` / `text_glow()` 不参与渲染，仅保留供 `verify.py` 复现旧文字笔画几何模板（第 9 项防「文字残留」检查需要它）。AI 侧提示词也硬性要求 `NO text at all`。

## 症状 → 改哪里

| 症状 | 定位 | 处理 |
|---|---|---|
| 成品中心有灰白棋盘格 | `soft_alpha()` 色距阈值过松 | 收紧 `dist/sat`，或原图背景不是中性色 → 重出 |
| 浅色细装饰整片消失 | `soft_alpha()` 误清 | 收紧 `bglike` 阈值（v4 已改 26/22） |
| 顶部小徽章下半被切 | 开窗上边界太低 | 固定 `DEFAULT_BOX` 上边界 0.28 |
| 开窗上沿毛边/黑边 | 原图画了波浪/云朵开窗 | 重出原图，强化 `REGULAR ROUNDED SQUARE` |
| 框外一圈白雾 / 粉雾 | 模型柔光 + `glow_layer` | `GLOW_ALPHA=0` + 外圈雾清零 |
| 磨砂颗粒、边缘发虚 | 半透明中间调过多 | `clean_edges()` 去噪 + smoothstep 硬化 |
| 边缘亮暗振铃毛边 | 锐化了 alpha | 只对 RGB 做 UnsharpMask |
| 右下角白色水印 | 平台水印 | `soft_alpha()` 右下角中性区清理 |
| 深色描边看起来像黑斑 | **不是缺陷** | 合成白底再看；透明 PNG 黑底预览的误导 |

## 放大倍数与体积

1024 → 2048 后单张 PNG 约 2.8–3.5 MB，24 张约 72 MB（v4 细节少时 29 MB）。网页展示请另生成 480px 缩略图，不要把原图直接塞进页面。
