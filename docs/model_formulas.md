# 模型公式说明

## 1. 二维环空网格

模型使用轴向深度 `s` 与周向角 `phi` 建立二维网格。偏心环空间隙以简化形式表示：

```text
h(phi, s) = h_mean(s) * [1 + e(s) * cos(phi)]
```

其中 `phi = 0` 定义为宽边，`cos(phi)=1` 时环空间隙最大；`phi = pi` 为窄边。

## 2. 宽/窄边速度权重

```text
w(phi, s) = [h(phi, s) / mean(h)]^n
```

示例程序默认 `n = 1.75`，用于体现宽边低阻通道的优先推进。

## 3. 水泥浆体积分数

```text
C(phi, s, t) = 1 / {1 + exp[(s - F(phi,t)) / delta]}
```

其中 `F(phi,t)` 为周向前缘推进距离，`delta` 为混浆带宽度。

## 4. 壁面残余与清洗

```text
R(phi, s, t) = exp[-k_clean * t/T * shear(phi,s)]
```

`R` 越大说明壁面残余越多，局部固井质量越差。

## 5. 局部与整体顶替效率

```text
eta(phi, s, t) = C(phi, s, t) * [1 - alpha * R(phi, s, t)]
eta_final = sum[eta(phi,s,t*) * h(phi,s)] / sum[h(phi,s)]
```

该表达式体现了环空间隙加权：宽边体积贡献更大，但窄边残余会拉低最终质量。

## 6. 诊断指标

```text
channeling_index = [max(F(phi,t)) - min(F(phi,t))] / mean(F(phi,t))
mixing_index = mean[C(phi,s,t) * (1 - C(phi,s,t))] * 4
```

通道化指数越高，说明宽边与窄边前缘差异越大；混浆指数越高，说明界面扩散与混合越明显。
