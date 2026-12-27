TARGET DECK: notes::2_java::notes
Q: 002_Redis 支持 Lua 脚本吗？
A:
# 002_Redis 支持 Lua 脚本吗？

支持。Redis 服务端内置了 Lua 解释器，客户端可以通过 `EVAL` 命令将 Lua 脚本发送给 Redis 执行。脚本中可以通过 `redis.call()` 调用 Redis 命令。