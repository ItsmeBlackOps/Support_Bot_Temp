# System Design Interview Framework

Use this framework to structure your system design answers.

## 1. Requirements Clarification (3-5 min)
- **Functional Requirements**: What should the system do? (e.g., "Users can post tweets", "Users can follow others")
- **Non-Functional Requirements**: Scalability, Consistency vs Availability (CAP theorem), Latency, Reliability.
- **Constraints**: Traffic (DAU/MAU), Read/Write ratio.

## 2. High-Level Design (5-10 min)
- Draw the main components:
  - Client -> Load Balancer -> Web Servers -> Application Servers
  - Database (SQL vs NoSQL logic)
  - Caching layer (Redis/Memcached)
  - Object Storage (S3) for media

## 3. Deep Dive (10-15 min)
- Focus on the bottleneck or complex part.
- **Database Schema**: Define tables and relationships.
- **API Design**: REST vs GraphQL endpoints.

## 4. Scaling & Bottlenecks (5 min)
- **Sharding**: How to partition data?
- **Replication**: Master-Slave for read scaling.
- **Failure Scenarios**: What happens if DB goes down?

## Key Concepts to Mention
- **Consistency Models**: Strong vs Eventual.
- **Load Balancing**: Round-robin, Least connections.
- **Caching Strategies**: Write-through, Write-back, Cache-aside.
