# 技术栈与版本规范_EAS与Java

## 1 Java

**版本** 8

**发行时间** [2014 年 3 月 18 日](https://openjdk.org/projects/jdk8/)

**选型理由**

EAS 和 Java 笔记以 Java 8 为基础。编写示例时使用该版本支持的语法和标准库，选择框架和客户端时也要核对其最低 Java 版本。[Java 8 API 文档](https://docs.oracle.com/javase/8/docs/api/)

## 2 Spring Boot

**版本** 2.7.18

**发行时间** [2023 年 11 月 23 日](https://spring.io/blog/2023/11/23/spring-boot-2-7-18-available-now)

**选型理由**

Spring Boot 2.7.18 支持 Java 8，也是 2.x 系列结束开源支持时发布的版本。固定到 2.7.18，便于按同一份依赖清单核对 Spring Data Redis 等组件的版本。[系统要求](https://docs.spring.io/spring-boot/docs/2.7.18/reference/html/getting-started.html#getting-started.system-requirements) · [发布说明](https://spring.io/blog/2023/11/23/spring-boot-2-7-18-available-now)

## 3 MySQL

**版本** 8.0

**发行时间** [2018 年 4 月 19 日](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-11.html)（[首个正式版 8.0.11](https://dev.mysql.com/doc/refman/8.0/en/upgrade-paths.html)）

**选型理由**

项目已确定使用 MySQL 8.0。涉及 SQL 语法、InnoDB 索引、事务和锁的面试题，统一依据 8.0 的行为解释示例和适用条件。[MySQL 8.0 InnoDB 手册](https://dev.mysql.com/doc/refman/8.0/en/innodb-storage-engine.html)

## 4 Redis

**版本** 7.2.4

**发行时间** [2024 年 1 月 9 日](https://github.com/redis/redis/blob/7.2.4/00-RELEASENOTES)

**选型理由**

Redis 7.2.4 支持用 `SET key value NX PX 毫秒数` 在加锁时设置过期时间，也支持通过 `EVAL` 执行 Lua 脚本，将持有者校验和解锁放在同一次脚本执行中。[SET 命令定义](https://raw.githubusercontent.com/redis/redis/7.2.4/src/commands/set.json) · [EVAL 命令定义](https://raw.githubusercontent.com/redis/redis/7.2.4/src/commands/eval.json)

Redis 服务端独立运行，Java 8 和 Spring Boot 2.7.18 并不限定其补丁版本。固定到 7.2.4，便于用同一版本的命令定义和源码复核分布式锁示例。

## 5 Redisson

**版本** 3.27.2

**发行时间** [2024 年 3 月 12 日](https://github.com/redisson/redisson/releases/tag/redisson-3.27.2)

**选型理由**

- **Java 兼容性** Redisson 3.27.2 将 Java 源码和编译目标版本设为 1.8，与文档采用的 Java 8 一致。[编译配置](https://github.com/redisson/redisson/blob/redisson-3.27.2/pom.xml)
- **Spring Boot 适配** Spring Boot 2.7.18 管理的 Spring Data Redis 版本为 2.7.18。使用 `redisson-spring-boot-starter` 3.27.2 时，应排除默认引入的 `redisson-spring-data-32`，改用同版本的 `redisson-spring-data-27`。[Spring Boot 依赖清单](https://docs.spring.io/spring-boot/docs/2.7.18/reference/html/dependency-versions.html) · [Starter 依赖](https://github.com/redisson/redisson/blob/redisson-3.27.2/redisson-spring-boot-starter/pom.xml) · [2.7 适配模块](https://github.com/redisson/redisson/blob/redisson-3.27.2/redisson-spring-data/redisson-spring-data-27/pom.xml)
- **源码复核** 固定到 3.27.2，便于按同一版本的实现解释 `RLock` 重入、看门狗续期失败和解锁时的持有者校验。[RedissonLock](https://github.com/redisson/redisson/blob/redisson-3.27.2/redisson/src/main/java/org/redisson/RedissonLock.java) · [RedissonBaseLock](https://github.com/redisson/redisson/blob/redisson-3.27.2/redisson/src/main/java/org/redisson/RedissonBaseLock.java)
