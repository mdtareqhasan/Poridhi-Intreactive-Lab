# Puku Agent --- Complete System Design & Implementation Plan Prompt

## Role

Act as a Senior Software Architect, Backend Engineer, DevOps Engineer,
AI Systems Engineer, and Application Security Engineer.

Your task is to produce a complete, professional, implementation-ready
System Design and Technical Implementation Plan for **Puku Interactive
Learning Hub**.

Do not start coding or modifying the existing VPS. This task is strictly
for research, system design, technical documentation, architecture
diagrams, workflow diagrams, and implementation planning.

## 1. Project Overview

Puku Interactive Learning Hub is an AI-powered interactive learning
platform that transforms traditional documentation-based learning into
hands-on, guided learning experiences.

Students should be able to:

1.  Select an interactive technical lab.
2.  Read concepts and step-by-step instructions.
3.  Execute commands in a browser-based terminal.
4.  Receive contextual AI assistance.
5.  Verify their work against the actual lab environment.
6.  Track progress and receive a final lab report.

Core capabilities:

-   Dynamic Content Rendering
-   AI-powered Explain / Hint / Debug
-   Real Environment Verification
-   Browser-based Terminal
-   Lab Session Management
-   Progress Tracking and Reporting
-   Versioned Lab Content Management

## 2. Infrastructure Context

The prototype will use an existing VPS.

Verified infrastructure:

-   OS: Ubuntu 24.04.5 LTS
-   CPU: 2 vCPU
-   RAM: 3.8 GiB
-   Currently available RAM: approximately 2.0 GiB
-   Disk: 48 GB total, 26 GB free
-   Docker Engine: 29.9.3
-   Docker Compose plugin: installed
-   Python: 3.12.3
-   Docker: cgroup v2, systemd driver
-   Nginx: installed and running
-   UFW: active
-   SSL: Certbot configured
-   Swap: not configured

Existing running services (must remain untouched):

**Fuel Supply Intelligence Platform:** - fuel-grafana -
fuel-prometheus - fuel-frontend - fuel-backend - fuel-postgres -
fuel-simulator-api

**CoU Bus Tracker:** - cou-bus-tracker-app - cou-bus-tracker-postgres

Existing ports include:

-   80, 443: Nginx
-   22: SSH
-   8080: existing Java application
-   127.0.0.1:13000: Grafana
-   127.0.0.1:19090: Prometheus
-   127.0.0.1:15173: Fuel frontend
-   127.0.0.1:18080: Fuel backend
-   127.0.0.1:18000: Simulator API
-   127.0.0.1:15432 and 5432: PostgreSQL

Existing Docker networks:

-   backend_default
-   fuel-platform_fuel-net
-   bridge
-   host
-   none

Existing Nginx domains:

-   kubijatra.com
-   fuel-demo.kubijatra.com
-   grafana-demo.kubijatra.com
-   prometheus-demo.kubijatra.com

Proposed new domain:

-   labs.kubijatra.com (not yet confirmed or configured)

Existing applications, databases, Docker networks, ports, Nginx
configurations, and firewall rules must not be disrupted.

Do not execute destructive commands or make infrastructure changes.

## 3. Architecture Requirements

Design a modular architecture covering:

1.  Frontend / Lab Portal
2.  Dynamic Rendering Engine
3.  Lab Content Management
4.  Backend API
5.  Authentication and Authorization
6.  Lab Session Manager
7.  Browser Terminal / WebSocket Gateway
8.  Restricted Lab Execution Environment
9.  AI Orchestrator
10. AI Context Builder
11. Verification Engine
12. Progress Tracking
13. Reporting
14. Database and Storage
15. Monitoring and Logging

Explain responsibilities, interfaces, dependencies, and communication
between modules.

## 4. Required Technical Research

Evaluate and recommend appropriate technologies.

**Frontend:** - React - TypeScript - Vite - xterm.js - React Flow or
Mermaid for diagrams

**Backend:** - FastAPI - Pydantic - WebSockets - SQLAlchemy or an
appropriate persistence layer

**Dynamic Content:** - YAML / JSON - JSON Schema - Component Registry -
Versioned Lab Specifications

**Execution:** - Docker - Restricted containers - Resource limits -
Session isolation - Terminal streaming

**AI:** - Provider-independent adapter - Gemini / OpenRouter / Groq as
possible providers - Context-aware prompting - Structured responses -
Rate limits and cost controls

**Database:** - Evaluate SQLite for the initial prototype. - Evaluate
PostgreSQL for future scale.

Do not assume that a third-party provider's free tier or model
availability is permanent. Verify current documentation when making
provider-specific claims.

## 5. Mandatory Diagrams

Create the following diagrams using Mermaid:

1.  System Context Diagram
2.  High-Level System Architecture
3.  Detailed Backend Architecture
4.  Frontend Component Architecture
5.  Dynamic Rendering Architecture
6.  AI Assistant Architecture
7.  AI Context Construction Flow
8.  Lab Execution Architecture
9.  Docker Isolation and Security Boundary Diagram
10. Student End-to-End Workflow
11. Lab Content Authoring and Publishing Workflow
12. Terminal WebSocket Sequence Diagram
13. Verification Engine Workflow
14. Database ER Diagram
15. Deployment Architecture
16. Nginx Reverse Proxy and Domain Routing Diagram
17. Session Lifecycle State Diagram
18. Failure Handling and Recovery Workflow

For every diagram, explain its purpose and the important design
decisions.

## 6. Dynamic Rendering Specification

Design a data-driven content rendering engine.

Define:

-   Lab content schema
-   Component registry
-   Supported component types
-   Schema validation
-   Version management
-   Content publishing
-   Preview functionality
-   Error handling
-   Backward compatibility

Initial component types:

-   text
-   heading
-   command
-   code
-   diagram
-   image
-   warning
-   quiz
-   verification
-   terminal
-   information

Provide sample YAML/JSON lab specifications and show how the frontend
renders them.

Do not execute commands simply because they appear in content.

## 7. AI Assistant Specification

Design three independent modes:

**Explain:** - Explain concepts in simple language.

**Hint:** - Guide students without immediately giving away the complete
solution.

**Debug:** - Analyze terminal output and verification failures.

Define:

-   Context Builder
-   Prompt Manager
-   Provider Adapter
-   Response Schema
-   Error Handling
-   Rate Limiting
-   Token and Cost Monitoring
-   Conversation Context Management

Explain how the AI receives:

-   Current lab
-   Current step
-   Student question
-   Terminal output
-   Previous verification result
-   Relevant conversation history

AI must not have unrestricted shell access or be treated as an
authoritative verification source.

## 8. Verification Engine Specification

Design an independent, deterministic verification system.

Define:

-   Verification check schema
-   Check registry
-   Allowlisted verification functions
-   Environment state inspection
-   Verification evidence
-   Pass/fail states
-   Retry handling
-   Timeout and error handling

Provide at least five example verification checks for a Linux beginner
lab.

Do not allow arbitrary Python execution or arbitrary shell commands from
uploaded lab content.

## 9. Security and Threat Model

Provide a threat model covering:

-   Command injection
-   Container escape
-   Host filesystem access
-   Docker socket exposure
-   Unauthorized WebSocket access
-   Cross-user session access
-   Path traversal
-   Resource exhaustion
-   API abuse
-   Prompt injection
-   AI data leakage
-   Secret exposure
-   Malicious lab content

Recommend appropriate controls.

Explicitly evaluate:

-   Non-root container users
-   Read-only root filesystem
-   Dropped Linux capabilities
-   no-new-privileges
-   Seccomp
-   AppArmor
-   Network isolation
-   CPU / RAM / PID limits
-   Execution timeouts
-   Session expiry
-   Automatic cleanup

Distinguish prototype-grade container isolation from stronger production
sandboxing.

## 10. Database and API Design

Create:

-   Database ERD
-   Table definitions
-   Relationships
-   Indexing recommendations
-   Data retention policy

Define REST API contracts and WebSocket contracts.

For every endpoint include:

-   HTTP method
-   Path
-   Purpose
-   Authentication requirements
-   Request schema
-   Response schema
-   Error responses
-   Rate limits

## 11. Deployment Plan

Design an isolated deployment for the existing VPS.

Requirements:

-   Separate project directory
-   Dedicated Docker network
-   No modification to existing projects
-   No conflicting public ports
-   Nginx reverse proxy
-   HTTPS
-   Backend-only AI API keys
-   Environment variable management
-   Persistent storage
-   Backup and recovery
-   Logging and monitoring

Evaluate resource usage carefully.

The initial target should be one lightweight concurrent Linux lab
session.

Do not recommend Kubernetes, multiple simultaneous lab VMs, or
resource-heavy services on this VPS without a documented capacity
justification.

## 12. Testing and Quality Assurance

Define a complete test strategy:

-   Unit Tests
-   API Tests
-   Integration Tests
-   WebSocket Tests
-   Dynamic Renderer Tests
-   AI Context Tests
-   Verification Tests
-   Security Tests
-   Load Tests
-   End-to-End Tests
-   Failure Recovery Tests

Define measurable acceptance criteria.

## 13. Implementation Roadmap

Break the implementation into:

**Phase 0: Research and Feasibility**

**Phase 1: System Design**

**Phase 2: Dynamic Content Renderer**

**Phase 3: Backend and Content Management**

**Phase 4: Lab Execution and Browser Terminal**

**Phase 5: AI Assistant Integration**

**Phase 6: Verification and Reporting**

**Phase 7: Deployment and Security Hardening**

For every phase specify:

-   Objectives
-   Tasks
-   Dependencies
-   Deliverables
-   Testing requirements
-   Acceptance criteria
-   Estimated complexity
-   Potential risks

Also identify what belongs in MVP and what should be postponed.

## 14. Required Documentation Output

Create a documentation directory:

``` text
docs/
├── 00-project-overview.md
├── 01-requirements-and-scope.md
├── 02-system-context.md
├── 03-high-level-architecture.md
├── 04-detailed-system-design.md
├── 05-frontend-architecture.md
├── 06-backend-architecture.md
├── 07-dynamic-rendering-engine.md
├── 08-ai-assistant-architecture.md
├── 09-lab-execution-architecture.md
├── 10-verification-engine.md
├── 11-database-design.md
├── 12-api-specification.md
├── 13-security-threat-model.md
├── 14-deployment-architecture.md
├── 15-testing-and-qa.md
├── 16-implementation-roadmap.md
├── 17-risk-register.md
└── 18-architecture-decisions.md
```

Also create:

-   README.md
-   Mermaid diagram source files if useful
-   Glossary.md
-   Technical assumptions and open questions

## 15. Quality Requirements

The final result must:

1.  Be technically consistent across all diagrams and documents.
2.  Clearly distinguish existing infrastructure from proposed
    infrastructure.
3.  Clearly distinguish prototype functionality from future production
    functionality.
4.  Avoid invented APIs or undocumented Poridhi/Puku integrations.
5.  Explain all critical architectural decisions.
6.  Include security and failure-handling considerations.
7.  Provide practical implementation instructions.
8.  Identify unknowns and explicitly mark assumptions.
9.  Avoid unnecessary complexity for a 2 vCPU / 4 GB VPS.
10. Be understandable to a CSE student while maintaining professional
    engineering standards.

## Final Instruction

First inspect the available project repository and existing
documentation.

Then research technical uncertainties where necessary.

Finally generate the complete documentation package.

Do not implement the application, deploy containers, modify Nginx,
change firewall rules, delete Docker cache, or alter existing VPS
services.

The goal is a reviewable, technically sound, implementation-ready
engineering blueprint---not merely a collection of attractive diagrams.
