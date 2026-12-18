TARGET DECK: notes::12月16日
Q: 003_Redis 对 Lua 脚本的支持
A: 
# 003_Redis 对 Lua 脚本的支持

## 1 Redis 如何执行 Lua 脚本

Lua 是一门轻量级的脚本语言，容易嵌入其他程序，支持条件判断、循环和函数。

Redis 内置了 Lua 解释器。客户端可以通过 `EVAL` 命令把 Lua 脚本和参数一起发送给 Redis。

Lua 脚本在服务端通过 `redis.call()` 调用 Redis 命令，最后把执行结果返回给客户端。

## 2 用 Lua 脚本判断并扣减库存

假设扣减数量是正整数。脚本先判断库存是否充足，充足就扣减并返回剩余库存，库存不足或库存键不存在就返回 `-1`。判断和扣减在同一段脚本里原子执行。

下面的命令尝试从 `stock:10001` 扣减 2 件库存。`1` 表示传入一个键，脚本用 `KEYS[1]` 取得键名，用 `ARGV[1]` 取得扣减数量。

```redis
EVAL "if tonumber(redis.call('GET', KEYS[1]) or '0') >= tonumber(ARGV[1]) then return redis.call('DECRBY', KEYS[1], ARGV[1]) else return -1 end" 1 stock:10001 2
```

## 3 术语和读音

`EVAL` 取自 Evaluate，意思是“求值”。在 Redis 中，`EVAL` 命令用于执行 Lua 脚本。

Lua 的英语读音为 `/ˈluː.ə/`。
<!--ID: 1797568646459-->
