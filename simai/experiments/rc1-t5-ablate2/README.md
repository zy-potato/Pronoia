# rc1-t5-ablate2：只闭环（去掉先验）补齐其余场景

用户 2026-12-21 要求两套图场景一致（“都补，TR-D 跑全 5 次”）：rc1-t5-ablate 只覆盖 TR-μ 和 TR-M × T-ToR，这里补 TR-D × T-ToR（10 次）、TR-M × T-RO51（2 次，SEED 1）、推理 mb2-rr（10 次）。与 rc1-t5-fix（E2）只差 `PRONOIA_PRIOR 0`。TR-D 全是环（B = S），先验不起作用，预期与 E2 逐流相同，正好验证这一点。`launch.sh` 等前一条链（OSCAR/Swift 对比）结束后开跑。
