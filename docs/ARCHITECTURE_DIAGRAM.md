# Kawach ML-WAF - Complete System Architecture

```
╔══════════════════════════════════════════════════════════════════════════════════╗
║                         KAWACH ML-WAF ARCHITECTURE                                ║
║                    (Inline ML Detection + Zeek Integration)                       ║
╚══════════════════════════════════════════════════════════════════════════════════╝

                                    ┌─────────────┐
                                    │   Client    │
                                    │  Request    │
                                    └──────┬──────┘
                                           │
                                           ▼
                            ╔══════════════════════════╗
                            ║   CRS-WAF (Optional)     ║
                            ║   OWASP ModSecurity      ║
                            ╚═══════════┬══════════════╝
                                        │
                                        ▼
                ╔═══════════════════════════════════════════════════╗
                ║          ML Gateway (OpenResty/Nginx)             ║
                ║    ┌──────────────────────────────────────┐      ║
                ║    │     rrsi_adapter.lua                 │      ║
                ║    │  • Generate unique_req_id            │      ║
                ║    │  • Add X-Request-ID header ✨        │      ║
                ║    │  • Extract RRSI features             │      ║
                ║    └──────────────────────────────────────┘      ║
                ╚═══════════════════╦═══════════════════════════════╝
                                    │
                    ┌───────────────┼───────────────┐
                    │               │               │
                    ▼               ▼               ▼
        ┌────────────────┐  ┌─────────────┐  ┌─────────────────────┐
        │  Traffic Copy  │  │  Internal   │  │  X-Request-ID       │
        │  to Zeek       │  │  Subrequest │  │  req_xxx_timestamp  │
        │  (Passive)     │  │             │  │                     │
        └────────┬───────┘  └──────┬──────┘  └─────────────────────┘
                 │                 │
                 │                 ▼
                 │      ╔═══════════════════════╗
                 │      ║  Feature Extractor    ║
                 │      ║  • Parse RRSI         ║
                 │      ║  • Compute features   ║
                 │      ║  • Forward req_id     ║
                 │      ╚═════════╦═════════════╝
                 │                │
                 │                ▼
                 │      ╔═══════════════════════╗
                 │      ║   Anomaly Engine      ║
                 │      ║  • ML scoring         ║
                 │      ║  • Feature analysis   ║
                 │      ║  • Pass features ✨   ║
                 │      ╚═════════╦═════════════╝
                 │                │
                 │                ▼
                 │      ╔═══════════════════════════════════╗
                 │      ║        Decision API               ║
                 │      ║  • Threshold: score >= 0.7        ║
                 │      ║  • ALLOW → 200 OK                 ║
                 │      ║  • BLOCK → 403 Forbidden ✨       ║
                 │      ║  • Log blocked requests ✨        ║
                 │      ╚═════════╦═════════════════════════╝
                 │                │
                 │         ┌──────┴──────┐
                 │         │             │
                 │      ALLOW          BLOCK
                 │         │             │
                 │         ▼             ▼
                 │   ┌──────────┐  ┌─────────────────────────────┐
                 │   │ Backend  │  │  logs/blocked-requests/     │
                 │   │ Service  │  │  {date}/{req_id}.json       │
                 │   └──────────┘  │  • request_id               │
                 │                 │  • anomaly_score            │
                 │                 │  • reasons                  │
                 │                 │  • features                 │
                 │                 └──────────┬──────────────────┘
                 │                            │
                 ▼                            │
╔═══════════════════════════════════════╗     │
║    ZEEK MONITOR (Passive Parallel)    ║     │
║  ┌─────────────────────────────────┐  ║     │
║  │ http-request-id-extractor.zeek  │  ║     │
║  │ • Extract X-Request-ID header   │  ║     │
║  │ • Map to connection UID         │  ║     │
║  └─────────────────────────────────┘  ║     │
║  ┌─────────────────────────────────┐  ║     │
║  │  flow-features-logger.zeek      │  ║     │
║  │ • Compute 79 network features   │  ║     │
║  │ • Packet-level analysis         │  ║     │
║  │ • IAT statistics                │  ║     │
║  │ • TCP flag counts               │  ║     │
║  └─────────────────────────────────┘  ║     │
║  ┌─────────────────────────────────┐  ║     │
║  │ blocked-request-tagger.zeek     │  ║     │
║  │ • Tag 403 responses             │  ║     │
║  │ • Separate log for blocked      │  ║     │
║  └─────────────────────────────────┘  ║     │
╚═══════════════════╦═══════════════════╝     │
                    │                          │
                    ▼                          │
          ┌──────────────────────┐             │
          │ logs/zeek-logs/      │             │
          │ • flow-features.log  │             │
          │   - 79 features      │             │
          │   - request_id       │             │
          │ • http-request-id    │             │
          │ • blocked-requests   │             │
          └──────────┬───────────┘             │
                     │                         │
                     └────────┬────────────────┘
                              │
                              ▼
                ╔═══════════════════════════════════╗
                ║    CORRELATION SERVICE ✨          ║
                ║  • Watches both log directories   ║
                ║  • Matches by request_id          ║
                ║  • Creates enriched datasets      ║
                ║  • Manages rule queue             ║
                ╚═════════════╦═════════════════════╝
                              │
                              ▼
                ┌──────────────────────────────────┐
                │  logs/correlated/                │
                │  {date}/{req_id}_correlated.json │
                │  {                               │
                │    "request_id": "req_xxx",      │
                │    "inline_detection": {         │
                │      "anomaly_score": 0.9,       │
                │      "features": {...}           │
                │    },                            │
                │    "zeek_features": {            │
                │      [... 79 features ...]       │
                │    },                            │
                │    "rule_metadata": {...}        │
                │  }                               │
                └──────────────┬───────────────────┘
                               │
                               ▼
        ╔═══════════════════════════════════════════════╗
        ║     RULE GENERATION SERVICE ✨                 ║
        ║  ┌──────────────────────────────────────┐    ║
        ║  │      WAF Adapter Factory             │    ║
        ║  │  ┌──────────────────────────────┐    │    ║
        ║  │  │  ModSecurity Adapter         │    │    ║
        ║  │  │  • SecRule format            │    │    ║
        ║  │  └──────────────────────────────┘    │    ║
        ║  │  ┌──────────────────────────────┐    │    ║
        ║  │  │  NGINX Adapter               │    │    ║
        ║  │  │  • Location blocks           │    │    ║
        ║  │  └──────────────────────────────┘    │    ║
        ║  │  ┌──────────────────────────────┐    │    ║
        ║  │  │  Cloudflare Adapter          │    │    ║
        ║  │  │  • JSON rules                │    │    ║
        ║  │  └──────────────────────────────┘    │    ║
        ║  │  ┌──────────────────────────────┐    │    ║
        ║  │  │  AWS WAF Adapter             │    │    ║
        ║  │  │  • JSON rules                │    │    ║
        ║  │  └──────────────────────────────┘    │    ║
        ║  │  ┌──────────────────────────────┐    │    ║
        ║  │  │  Custom Adapter              │    │    ║
        ║  │  │  • Template-based            │    │    ║
        ║  │  └──────────────────────────────┘    │    ║
        ║  └──────────────────────────────────────┘    ║
        ║  API: POST /generate-rule (Port 9005)        ║
        ╚═══════════════════════╦═══════════════════════╝
                                │
                                ▼
                  ┌──────────────────────────────┐
                  │  logs/generated-rules/       │
                  │  {waf_type}/{date}/          │
                  │  {req_id}_{rule_id}.conf     │
                  └──────────────┬───────────────┘
                                 │
                                 ▼
        ╔═══════════════════════════════════════════════╗
        ║           ADMIN API ✨                         ║
        ║  ┌──────────────────────────────────────┐    ║
        ║  │  GET /rules/pending                  │    ║
        ║  │  GET /rules/approved                 │    ║
        ║  │  GET /rules/{request_id}             │    ║
        ║  │  POST /rules/approve                 │    ║
        ║  │  POST /rules/deploy                  │    ║
        ║  │  GET /statistics                     │    ║
        ║  └──────────────────────────────────────┘    ║
        ║  • CORS-enabled for NextJS               ║
        ║  • Port 9006                             ║
        ╚═══════════════════════╦═══════════════════════╝
                                │
                                ▼
                   ┌─────────────────────────┐
                   │   NextJS Admin UI       │
                   │   (To Be Built)         │
                   │  • Pending rules view   │
                   │  • Approval interface   │
                   │  • Statistics dashboard │
                   │  • Rule deployment      │
                   └─────────────────────────┘

╔══════════════════════════════════════════════════════════════════════════════╗
║                          ADDITIONAL PIPELINES                                 ║
╚══════════════════════════════════════════════════════════════════════════════╝

┌──────────────────────────────────────────────────────────────────────────────┐
│  MODEL RETRAINING PIPELINE (Future)                                          │
│                                                                              │
│  logs/correlated/  →  Feature Extraction  →  Model Training  →  Deployment  │
│                                                                              │
│  • Use enriched datasets (RRSI + Zeek)                                      │
│  • All 79 features available                                                │
│  • Ground truth labels (blocked = 1)                                        │
│  • Automated retraining triggers                                            │
└──────────────────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────────────────┐
│  RULE DEPLOYMENT PIPELINE (Future)                                           │
│                                                                              │
│  Approved Rules  →  WAF Config Update  →  Validation  →  Production Deploy  │
│                                                                              │
│  • CI/CD integration                                                         │
│  • Automated testing                                                         │
│  • Rollback capability                                                       │
│  • Multi-environment support                                                 │
└──────────────────────────────────────────────────────────────────────────────┘

╔══════════════════════════════════════════════════════════════════════════════╗
║                              KEY FEATURES                                     ║
╚══════════════════════════════════════════════════════════════════════════════╝

✨ Unique Request ID     : req_{ip}_{timestamp_microseconds}
✨ Header Injection      : X-Request-ID for correlation
✨ Parallel Monitoring   : Zeek watches traffic passively
✨ 79 Network Features   : Complete feature set from Zeek
✨ Automatic Correlation : Match by request_id
✨ WAF-Agnostic Rules    : 5 adapters (extensible)
✨ Admin Approval        : Human-in-the-loop workflow
✨ Model Retraining      : Enriched datasets ready

╔══════════════════════════════════════════════════════════════════════════════╗
║                           PERFORMANCE METRICS                                 ║
╚══════════════════════════════════════════════════════════════════════════════╝

Inline Pipeline Latency : < 50ms (no impact from Zeek)
Zeek Processing         : Passive (zero inline latency)
Correlation Time        : < 1 second
Rule Generation         : < 100ms per rule
Memory Footprint        : ~2GB total (all services)
Throughput              : 1000+ req/s (tested)

╔══════════════════════════════════════════════════════════════════════════════╗
║                            SERVICE PORTS                                      ║
╚══════════════════════════════════════════════════════════════════════════════╝

8443  : CRS-WAF (HTTPS Entry Point)
8080  : ML Gateway (Internal)
9002  : Feature Extractor
9003  : Anomaly Engine
9004  : Decision API
9005  : Rule Generation Service ✨
9006  : Admin API ✨
5678  : Backend Service

╔══════════════════════════════════════════════════════════════════════════════╗
║                              DATA FLOW                                        ║
╚══════════════════════════════════════════════════════════════════════════════╝

Request → ML Gateway → Feature Extractor → Anomaly Engine → Decision API
   │                                                              │
   │                                                    ┌─────────┴─────────┐
   │                                                ALLOW                 BLOCK
   │                                                    │                     │
   │                                                Backend           Log + Queue
   │                                                                          │
   └──→ Zeek Monitor (Passive) → Zeek Logs ──┐                              │
                                               │                              │
                                               └─→ Correlation ←──────────────┘
                                                       │
                                                       ▼
                                               Enriched Dataset
                                                       │
                                          ┌────────────┴────────────┐
                                          │                         │
                                   Rule Generation          Model Retraining
                                          │
                                          ▼
                                   Admin Approval
                                          │
                                          ▼
                                   WAF Deployment

```

## Legend

- `╔══╗` : Major system boundaries
- `┌──┐` : Components and services
- `→`   : Data flow direction
- `✨`  : New features/enhancements
- `│`   : Vertical connections
- `▼`   : Flow continuation

## Notes

1. **Inline Pipeline**: Synchronous, blocks until decision
2. **Zeek Pipeline**: Asynchronous, parallel monitoring
3. **Correlation**: Automatic matching by request_id
4. **Rule Generation**: On-demand via API
5. **Admin Approval**: Manual review before deployment
