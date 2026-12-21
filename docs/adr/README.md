# Architecture Decision Records

ADRs capture durable architecture decisions and their consequences. Use one ADR
per decision. Keep decisions small enough that they can be reviewed and revised
independently.

## Template

Use [0000-template.md](0000-template.md) for new records.

## Records

- [0001 Use neuriplo-platform as architecture control plane](0001-use-platform-as-architecture-control-plane.md)
- [0002 Centralize cross-repo control plane](0002-centralize-cross-repo-control-plane.md)
- [0003 Keep executable runners in owning repositories](0003-keep-runners-in-owning-repos.md)
- [0004 Rename vision-core and vision-inference to neuriplo-tasks and neuriplo-infer](0004-rename-vision-repos-to-neuriplo-tasks-infer.md)
- [0005 Create a dedicated neuriplo-ui repository for the Qt UI (superseded by 0012)](0005-create-neuriplo-ui-repo.md)
- [0006 Serve generative tasks over OpenAI-compatible endpoints, keep predictive tasks on KServe V2](0006-generative-serving-over-openai-protocol.md)
- [0009 Evolve platform focus to AI Infrastructure and GPU-first serving](0009-evolve-to-ai-infrastructure-gpu-serving-platform.md)
- [0010 Generalize task domains beyond computer vision](0010-generalize-task-domains.md)
- [0011 Serve ensembles as a native runtime pipeline model kind](0011-ensemble-pipeline-serving.md)
- [0012 Adopt browser-based neuriplo-ui as the operator application layer](0012-adopt-browser-neuriplo-ui.md)
- [0013 Create the nert repository for the Neuriplo Engine Runtime](0013-create-nert-repository.md)
- [0014 Generic profiles with executor-neutral scheduling](0014-generic-profiles-executor-neutral-scheduling.md)
- [0015 Derive release facts and freeze compatibility sets](0015-derived-release-matrix.md)
- [0016 Adopt trunk-based development on main and explicit repository service tiers](0016-adopt-trunk-based-development-and-repo-tiers.md)
- [0017 Keep repository boundaries after the consolidation audit](0017-keep-repository-boundaries-after-consolidation-audit.md)
