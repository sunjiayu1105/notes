# 技术栈与版本规范_EAS与Java

适用于 `01_eas/` 和 `03_java/` 的面试文档。技术栈及依赖仅选用 2020 年 1 月 1 日前正式发布的稳定版本。示例和技术结论以下列版本为准，涉及版本差异时注明分界。

## 1 版本与兼容性

1. [Java 8](https://openjdk.org/projects/jdk8/)（2014-03-18）。编译和运行环境固定为 Java 8，框架、驱动和客户端及其传递依赖均须兼容 Java 8。
2. [Spring Boot 2.2.2.RELEASE](https://repo.maven.apache.org/maven2/org/springframework/boot/spring-boot/2.2.2.RELEASE/)（2019-12-06）。默认管理 MySQL Connector/J 8.0.18 和 Spring Data Redis 2.2.3.RELEASE。[依赖清单](https://docs.spring.io/spring-boot/docs/2.2.2.RELEASE/reference/html/appendix-dependency-versions.html)
3. [MySQL 8.0.18](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-18.html)（2019-10-14）。使用 Spring Boot 默认管理的 JDBC 驱动。[驱动发布说明](https://dev.mysql.com/doc/relnotes/connector-j/en/news-8-0-18.html)
4. [Redis 5.0.7](https://github.com/redis/redis/blob/5.0.7/00-RELEASENOTES)（2019-11-19）。命令和 Lua 脚本以该版本服务端支持的功能为准。
5. [Redisson 3.12.0](https://repo.maven.apache.org/maven2/org/redisson/redisson/3.12.0/)（2019-12-26）。支持 Java 8。使用 `redisson-spring-boot-starter:3.12.0` 时，默认引入 `redisson-spring-data-22:3.12.0`，对应 Spring Data Redis 2.2.x。[JDK 兼容范围](https://github.com/redisson/redisson/blob/redisson-3.12.0/README.md) · [Starter 依赖](https://github.com/redisson/redisson/blob/redisson-3.12.0/redisson-spring-boot-starter/pom.xml)
6. [Canal 1.1.4](https://github.com/alibaba/canal/releases/tag/canal-1.1.4)（2019-09-02）。Canal Server 和 Java 客户端统一使用 1.1.4。订阅 MySQL 8.0.18 的行级变更时，启用 binlog，设置 `binlog_format=ROW`、`binlog_row_image=FULL`。[Java 版本与依赖](https://github.com/alibaba/canal/blob/canal-1.1.4/pom.xml)
7. [Elasticsearch（ES）7.5.1](https://repo.maven.apache.org/maven2/org/elasticsearch/elasticsearch/7.5.1/)（2019-12-17）。服务端和业务应用的 Java High Level REST Client 统一使用 7.5.1。Spring Boot 2.2.2.RELEASE 应用须统一覆盖 ES 核心库和客户端的默认版本，并核对 Maven 依赖树。Canal 1.1.4 的 ES 适配器依赖 ES 6.4.3 和预览版 `fastsql:2.0.0_preview_855`，按稳定版要求排除该适配器。[最低 Java 运行版本](https://github.com/elastic/elasticsearch/blob/v7.5.1/buildSrc/src/main/resources/minimumRuntimeVersion) · [适配器依赖](https://github.com/alibaba/canal/blob/canal-1.1.4/client-adapter/elasticsearch/pom.xml)
8. [Apache RocketMQ 4.6.0](https://archive.apache.org/dist/rocketmq/4.6.0/)（2019-11-25）。NameServer、Broker 和业务应用的 `rocketmq-client` 统一使用 4.6.0。Canal 1.1.4 自带的 RocketMQ 客户端为 4.5.2，直接投递到 4.6.0 Broker 前须验证消息发送、重试和消费。[Java 版本](https://github.com/apache/rocketmq/blob/rocketmq-all-4.6.0/pom.xml) · [Canal 依赖](https://github.com/alibaba/canal/blob/canal-1.1.4/pom.xml)

## 2 升级规则

在上述时间范围内，优先选择当前系列中包含所需修复的稳定版本。核对所跨版本的变更说明，独立组件分批升级，强依赖组件一起验证。上线前验证关键业务结果和回退方案。

### 2.1 Spring Boot

限定在 2.2.x。若问题出在具体依赖，优先评估单独升级该依赖，并核对 Maven 依赖树。

### 2.2 MySQL

优先在 8.0.x 内升级，按官方支持的路径执行。重点核对 JDBC 兼容性、配置默认值和关键 SQL 的执行计划。[升级路径](https://dev.mysql.com/doc/refman/8.0/en/upgrade-paths.html)

### 2.3 Redis

优先在 5.0.x 内升级。跨系列前确认客户端兼容新旧服务端，混合部署期间只使用双方都支持的命令和脚本。

### 2.4 Redisson

优先在 3.12.x 内升级，Starter、核心包和适配模块使用同一版本。滚动升级前验证新旧客户端能互读数据，并对同一把锁保持互斥。

### 2.5 Canal

优先在 1.1.x 内升级。验证 MySQL binlog 解析、消费位点恢复和重复投递时的幂等处理。

### 2.6 Elasticsearch

优先在 7.5.x 内升级。先升级集群，再升级 Java 客户端。验证索引映射、批量写入和查询结果。

### 2.7 RocketMQ

优先在 4.6.x 内升级。验证新旧客户端与 Broker 的兼容性，重点检查消息收发、失败重试和消费进度恢复。
