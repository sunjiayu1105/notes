TARGET DECK: notes::2_java::notes
Q: 002_Redis 对 Lua 脚本的支持
A: 
# 002_Redis 对 Lua 脚本的支持

Redis 服务端内置了 Lua 解释器，可以执行 Lua 脚本。客户端通过 `EVAL` 命令把脚本和参数发送给 Redis 服务端，Lua 脚本可以通过 `redis.call()` 调用 Redis 命令，读取或修改 Redis 数据。

## 1 通过 EVAL 执行脚本

例如，下面的命令把 `user:count` 的值增加 5：

```bash
redis-cli EVAL "return redis.call('INCRBY', KEYS[1], ARGV[1])" 1 user:count 5
```

这条命令中，`EVAL` 是 Redis 提供的命令，后面依次是 Lua 脚本、键的数量、键名和普通参数。`EVAL` 取自英文 evaluate（求值），常读作 /ɪˈvæl/。

这段命令中的 Lua 脚本是：
```lua
return redis.call('INCRBY', KEYS[1], ARGV[1])
```

## 2 使用 redis.call() 调用命令

Redis 会把 `redis` 对象提供给 Lua 脚本使用，Lua 脚本通过这个对象的 `call()` 方法调用 Redis 命令。

上面的脚本通过 `redis.call('INCRBY', KEYS[1], ARGV[1])` 调用了 Redis 的 `INCRBY` 命令，并返回执行结果。

## 3 传递脚本参数

`KEYS` 用来保存 Redis 的键名参数，`ARGV` 用来保存其他业务参数。示例中的 `user:count` 会放在 `KEYS[1]` 中，`5` 会放在 `ARGV[1]` 中，前面的 `1` 表示命令中有一个键名参数。

## 4 处理命令错误

如果 `redis.call()` 执行命令出错，脚本通常会停止。需要捕获错误并继续处理时，可以使用 `redis.pcall()`。其中 `p` 表示 `protected`，可以理解为“受保护的调用”。
<!--ID: 1797644680590-->
