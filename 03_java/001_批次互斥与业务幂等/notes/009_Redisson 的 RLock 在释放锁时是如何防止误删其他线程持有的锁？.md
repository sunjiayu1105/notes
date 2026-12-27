TARGET DECK: notes::2_java::notes
Q: 009_Redisson 的 RLock 在释放锁时是如何防止误删其他线程持有的锁？
A:
# 009_Redisson 的 RLock 在释放锁时是如何防止误删其他线程持有的锁？

Redisson 把客户端唯一标识和线程 ID 组合起来，作为 Redis 哈希表里的字段名，字段值记录这个线程持有锁的次数。

调用 `unlock()` 时，Lua 脚本先检查当前线程对应的字段。如果字段不存在，脚本就不会删除锁，客户端会抛出 `IllegalMonitorStateException`。如果字段存在，就把次数减 1，减到 0 才删除锁键并发布解锁通知。

这些操作在同一个脚本里完成，其他客户端的命令无法在校验和删除之间插进来。

[详细说明](../tmp/001_怎样用 Redis 实现分布式锁？为什么释放锁前要校验持有者？.md)
