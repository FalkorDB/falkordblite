Upgrade the bundled FalkorDB module to v6.4.0, which adds the native Range index and lets writes run concurrently with reads on graphs without full-text or vector indexes.

Before upgrading, back up persisted databases. FalkorDB v6.4.0 cannot load an RDB containing a graph with more than 65,535 relationship types. If affected, stay on FalkorDB Lite v0.13.1 (FalkorDB v6.2.1) and use it to open your pre-upgrade backup.
