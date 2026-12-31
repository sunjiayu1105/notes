# 032_MySQL InnoDB 慢查询_如何优化 InnoDB 存储引擎？

来源文档：[14_MySQL InnoDB慢查查看以及优化.md](<../sources/14_MySQL InnoDB慢查查看以及优化.md>)

InnoDB 通过内存缓存减少磁盘访问，修改后的数据最终会写入磁盘，并通过事务机制保障 ACID 特性。

优化 InnoDB 存储引擎，可以从三个方面入手：一是适当增大 Buffer Pool，二是适当增大 Redo Log 容量，三是根据业务一致性要求选择合适的事务隔离级别。

## 1 增大 Buffer Pool

Buffer Pool 是 InnoDB 用于缓存数据的内存区域，默认大小为 128 MB。

适当增大 Buffer Pool，可以让更多数据缓存在内存中，减少磁盘 I/O。

在数据库独占服务器的情况下，可以将服务器内存的 50%～70% 作为 Buffer Pool 大小的初始配置参考，再根据实际内存使用情况进行调整。

例如，将 Buffer Pool 调整为 384 MB。

```sql
SET GLOBAL innodb_buffer_pool_size = 402653184;
```

## 2 增大 Redo Log 容量

可以适当增大 Redo Log 的容量。

## 3 优化事务隔离级别

在满足业务一致性要求的前提下，可以评估是否将事务隔离级别从默认的可重复读（RR）调整为读已提交（RC）。

在 RC 隔离级别下，InnoDB 在搜索和索引扫描时通常不会使用间隙锁，有助于减少锁竞争，提高并发性能。但同一事务内的两次普通查询可能读到不同的已提交数据，出现不可重复读。
