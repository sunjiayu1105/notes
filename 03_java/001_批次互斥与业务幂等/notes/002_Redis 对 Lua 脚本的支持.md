TARGET DECK: notes::2_java::notes
Q: 002_Redis 对 Lua 脚本的支持
A: 
# 002_Redis 对 Lua 脚本的支持

Redis 服务端内置了 Lua 解释器。客户端通过 `EVAL` 把脚本和参数发给 Redis，脚本里可以用 `redis.call()` 执行 Redis 命令。

比如我要给计数器加 5，就把计数器的键名放在 `KEYS` 里，把 5 放在 `ARGV` 里。脚本取出这两个参数，调用 `INCRBY`，再把更新后的值返回给客户端。如果需要在脚本里捕获命令错误，可以用 `redis.pcall()`。
