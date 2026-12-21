TARGET DECK: notes::2_java::2026-12-16
Q: 004_怎样用 Redis 实现分布式锁？
A:
# 004_怎样用 Redis 实现分布式锁？

我们使用 Redisson 提供的 `RLock` 实现分布式锁。以执行批次为例。

## 1 确定锁键

我们用批次的唯一标识作为锁键。这样，多个服务实例处理同一个批次时会竞争同一把锁，不同批次可以并行执行。

## 2 尝试加锁

我先将锁键 `lockKey` 传入 `RedissonClient` 的 `getLock(lockKey)` 方法，获取 `RLock` 锁对象。

然后调用 `RLock` 的无参 `tryLock()` 方法尝试加锁。抢不到锁就跳过这次执行，抢到锁才进入 `try` 代码块处理批次。

## 3 自动续期

由于没有指定锁的租期，加锁成功后，Redisson 会自动启动看门狗机制，在任务执行期间定期给锁续期。

## 4 释放锁

最后，在 `finally` 代码块中调用 `RLock` 的 `unlock()` 方法释放锁。

如果当前线程已经失去锁，Redisson 会抛出 `IllegalMonitorStateException`。
<!--ID: 1797644680465-->
