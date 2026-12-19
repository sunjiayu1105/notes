TARGET DECK: notes::2_java::2026-12-16
Q: 002_Redis 对 Lua 脚本的支持
A:
# 002_Redis 对 Lua 脚本的支持

Redis 内置了 Lua 解释器，可以直接执行 Lua 脚本。

Redis 客户端通过 `EVAL` 命令把 Lua 脚本和参数一起发送给 Redis 服务端。

Redis 服务端执行脚本时，Lua 脚本可以通过 `redis.call()` 调用 Redis 命令。脚本执行完后，Redis 服务端把执行结果返回给 Redis 客户端。

`EVAL` 取自英文 evaluate（求值），常读作 /ɪˈvæl/。
<!--ID: 1797644680590-->
