TARGET DECK: notes::2_java::notes
Q: 003_Redis 如何执行 Lua 脚本？如何传递参数并调用 Redis 命令？
A:
# 003_Redis 如何执行 Lua 脚本？如何传递参数并调用 Redis 命令？

Redis 服务端内置了 Lua 解释器。客户端通过 `EVAL` 把脚本和参数发给 Redis，脚本里可以用 `redis.call()` 执行 Redis 命令。

比如我要给计数器加 5，就把计数器的键名放在 `KEYS` 里，把 5 放在 `ARGV` 里。脚本取出这两个参数，调用 `INCRBY`，再把更新后的值返回给客户端。如果需要在脚本里捕获命令错误，可以用 `redis.pcall()`。

[详细说明](../tmp/001_怎样用 Redis 实现分布式锁？为什么释放锁前要校验持有者？.md)
