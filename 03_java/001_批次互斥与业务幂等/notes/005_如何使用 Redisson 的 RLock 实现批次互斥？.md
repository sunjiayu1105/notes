TARGET DECK: notes::2_java::notes
Q: 005_如何使用 Redisson 的 RLock 实现批次互斥？
A:
# 005_如何使用 Redisson 的 RLock 实现批次互斥？

我会用批次的唯一标识构造锁键，让所有处理同一批次的实例竞争同一把锁，不同批次可以并行处理。

先调用 Redisson 的 `getLock()` 拿到锁对象，再调用无参的 `tryLock()` 尝试加锁。拿不到锁就跳过这次执行，拿到锁才进入 `try` 代码块处理批次。因为没有指定租期，Redisson 会启动看门狗，定期给锁续期。

最后在 `finally` 里调用 `unlock()` 释放锁。如果当前线程已经失去锁，解锁时会抛出 `IllegalMonitorStateException`。
