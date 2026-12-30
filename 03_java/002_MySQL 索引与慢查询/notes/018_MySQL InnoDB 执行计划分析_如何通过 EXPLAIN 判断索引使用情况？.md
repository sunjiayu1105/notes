# 018_MySQL InnoDB 执行计划分析_如何通过 EXPLAIN 判断索引使用情况？

我会先看 `possible_keys` 和 `key`，确认有哪些候选索引、最终选了哪个。接着看 `type`，区分等值查找、范围扫描和全索引扫描。只看 `key` 有值，还不知道能缩小多少扫描范围。

如果选了联合索引，我会结合 `key_len` 和列定义，推断查找最多用到了前几列。做等值查找时，再看 `ref`，确认这些列是和常量比较，还是和其他表的列比较。

## 1 优化器选了哪个索引

比如，订单表 `orders` 有两个普通索引，分别是单列索引 `idx_status(status)` 和联合索引 `idx_user_status(user_id, status)`。其中，`user_id` 是 `BIGINT NOT NULL`，`status` 是 `TINYINT NOT NULL`。

查询用户 1001 下状态为 1 的订单时，可以这样查看执行计划。

```sql
EXPLAIN FORMAT=TRADITIONAL
SELECT * FROM orders WHERE user_id = 1001 AND status = 1;
```

假设 `EXPLAIN` 输出中这五列的结果如下。

| type | possible_keys | key | key_len | ref |
| --- | --- | --- | --- | --- |
| ref | idx_status,idx_user_status | idx_user_status | 9 | const,const |

- `possible_keys` 表示 MySQL 可以用来查找匹配行的候选索引。这里 `idx_status` 和 `idx_user_status` 都是候选索引。
- `key` 表示优化器实际选择使用的索引。这里选中了联合索引 `idx_user_status`。

## 2 这个索引用到了哪几列

- `type` 为 `ref`，说明 MySQL 通过索引做等值查找。
- `key_len` 表示使用的索引键的最大长度，单位是字节。通过联合索引查找时，可以结合字段类型、长度和是否允许为 `NULL` 等信息，推断查找时最多用到了哪些索引列。这里两列都不允许为 `NULL`，`user_id` 占 8 字节，`status` 占 1 字节，合计 9 字节。
- `ref` 表示与索引列进行比较的常量或其他列。这里的 `const,const` 表示两个索引列都与常量比较，分别对应 `user_id = 1001` 和 `status = 1`。

## 3 为什么还要看访问方式

上例中的 `key_len = 9` 配合 `type = ref` 和 `ref = const,const`，可以判断两列都用于等值查找。换成全索引扫描，即使显示了完整的键长度，也不能据此推断两列都参与了查找。

即使 `possible_keys` 为 `NULL`，MySQL 也可能为了利用覆盖索引而选择全索引扫描，此时 `key` 仍然有值，`type` 为 `index`。
