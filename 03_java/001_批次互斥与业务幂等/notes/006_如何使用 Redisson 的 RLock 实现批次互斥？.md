TARGET DECK: notes::2_java::notes
Q: 006_如何使用 Redisson 的 RLock 实现批次互斥？
A:
# 006_如何使用 Redisson 的 RLock 实现批次互斥？

我会用批次的唯一标识构造锁键，让所有处理同一批次的实例竞争同一把锁，不同批次可以并行处理。

先调用 Redisson 的 `getLock()` 拿到锁对象，再调用无参的 `tryLock()` 尝试加锁。拿不到锁就跳过这次执行，拿到锁才进入 `try` 代码块处理批次。因为没有指定租期，Redisson 会启动看门狗，定期给锁续期。

最后在 `finally` 里调用 `unlock()` 释放锁。如果当前线程已经失去锁，解锁时会抛出 `IllegalMonitorStateException`。

我会单独捕获这个异常并记录日志，避免解锁异常覆盖原来的业务异常。如果业务执行成功，就正常返回。如果业务执行失败，就继续向上抛出原来的业务异常。

[详细说明](../tmp/001_怎样用 Redis 实现分布式锁？为什么释放锁前要校验持有者？.md)
