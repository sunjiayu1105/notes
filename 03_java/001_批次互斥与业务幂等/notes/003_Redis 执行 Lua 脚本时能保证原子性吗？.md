TARGET DECK: notes::2_java::notes
Q: 003_Redis 执行 Lua 脚本时能保证原子性吗？
A:
# 003_Redis 执行 Lua 脚本时能保证原子性吗？

Redis 能保证 Lua 脚本执行期间，同一节点上其他客户端的读写命令不会插进来，但脚本出错时，Redis 不会自动回滚之前的写入。