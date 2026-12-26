# neuriplo platform

Architecture control plane for a GPU-first AI inference serving ecosystem.

Browsable documentation: <https://neuriplo.github.io/neuriplo-platform/>.

> **Always use tagged releases when they exist.** Consume or pin component
> repositories at the release tags recorded in [`versions.yaml`](versions.yaml)
> and the [release matrix](docs/architecture/release-matrix.md). For a
> repository that has not been tagged yet, use the tracked branch and exact
> commit recorded there; never substitute another branch tip or feature branch.

Neuriplo Platform validates cross-repository compatibility between:

- task contracts
- backend execution
- first-party inference runtime (experimental)
- local inference applications
- browser operator applications and E2E workflows
- KServe V2 clients
- KServe-compatible serving runtime
- video/image source layers

It publishes version sets, integration evidence, benchmark baselines,
failure-mode expectations, and architecture decisions across:

- [`neuriplo-tasks`](https://github.com/neuriplo/neuriplo-tasks): domain and task layer (CV tasks as first domain)
- [`neuriplo`](https://github.com/neuriplo/neuriplo): GPU-first backend abstraction layer and backend capability reporting
- [`nert`](https://github.com/neuriplo/nert): Neuriplo Engine Runtime, an experimental dependency-free first-party ONNX inference runtime consumed by `neuriplo` as its `NERT` backend
- [`neuriplo-infer`](https://github.com/neuriplo/neuriplo-infer): local and remote inference application layer, including benchmark scenario execution
- [`neuriplo-ui`](https://github.com/neuriplo/neuriplo-ui): browser operator application, local API adapter, capability discovery, and browser E2E harness
- [`neuriplo-kserve-client`](https://github.com/neuriplo/neuriplo-kserve-client): standalone KServe V2 / Open Inference Protocol client library (backend-agnostic HTTP/gRPC client with retry, TLS, auth, model repository extension) consumed by `neuriplo-infer`
- [`neuriplo-kserve-runtime`](https://github.com/neuriplo/neuriplo-kserve-runtime): serving and runtime layer with dynamic batching, scheduling, and multi-GPU placement
- [`videocapture`](https://github.com/olibartfast/videocapture): video and image source layer consumed by `neuriplo-infer` (CV task domain only)

It should not contain runtime business logic, model-specific implementation,
backend execution code, or serving implementation code. Those responsibilities
remain in their owning repositories.

## Repository Layout

```text
neuriplo-platform/
|- docs/
|   |- architecture/
|   `- adr/
|- specs/
|- contracts/
|- examples/
|- integration-tests/
|- ops/
|   |- runbooks/
|   `- slurm/
|- docker/
`- versions.yaml
```

## Operating Model

For every major platform change:

1. Write an ADR.
2. Update or add the target architecture documentation.
3. Implement the smallest viable version in the owning repository.
4. Add focused tests in the owning repository and integration coverage here.
5. Update contracts, examples, and the version matrix.

## Ownership

```text
neuriplo-tasks          = domain/task layer (CV tasks as first domain)
neuriplo                = GPU-first backend abstraction layer
nert                    = first-party ONNX inference runtime (experimental; consumed by neuriplo)
neuriplo-infer          = local application layer
neuriplo-ui             = browser operator application and local API adapter
neuriplo-kserve-client  = standalone KServe V2 / Open Inference Protocol client library (consumed by neuriplo-infer)
neuriplo-kserve-runtime = serving/runtime layer with dynamic batching, scheduling, multi-GPU placement
videocapture            = video/image source layer (CV task domain)
neuriplo-platform       = architecture control plane
```

## Operations

Cross-repository operational assets live in [`ops/`](ops/README.md). The
topology is in [`ops/CLUSTER_MAP.yaml`](ops/CLUSTER_MAP.yaml), and the allowed
automated change classes are in [`ops/policies.yaml`](ops/policies.yaml).

### Slurm batch builds

Backend image builds run in parallel on a Slurm cluster. The controller runs
`slurmctld`, every build worker runs `slurmd`, and all nodes share one Slurm
major/minor release and one munge key. Job identity and evidence stay
executor-neutral per the [scheduler job contract](contracts/scheduler-job-contract.md);
the profiles that jobs target come from
[heterogeneous placement](docs/architecture/heterogeneous-placement.md).

- [Slurm backend builds runbook](ops/runbooks/slurm-backend-builds.md):
  daemon bring-up (`slurmctld`, `slurmd`, `munge`), `sbatch` dispatch,
  version-matching and UID/GID notes, ARM worker exceptions, and teardown.
- [Slurm binding helper](ops/slurm/README.md): renders local-only
  `slurm.conf` node and partition lines from the untracked operator inventory.
- [Scheduled validation session runbook](ops/runbooks/scheduled-validation-session.md):
  the session lifecycle that wraps any executor, including Slurm.
- [Heterogeneous hardware placement](docs/architecture/heterogeneous-placement.md):
  profile definitions used by Slurm constraints and GRES bindings.

Do not commit hostnames, addresses, credentials, or private paths. Rendered
`slurm.conf` output stays on the operator machine.

## Getting Started

New contributor? Start with [CONTRIBUTING.md](CONTRIBUTING.md) -- it covers
bootstrapping, validation, and what to read first.

Core reference:

- [Mission](specs/mission.md), [tech stack](specs/tech-stack.md), and [roadmap](specs/roadmap.md)
- [Architecture overview](docs/architecture/overview.md)
- [ADR index](docs/adr/README.md)
- [Contract index](contracts/README.md)
- [Derived release matrix](docs/architecture/release-matrix.md) and [versions.yaml](versions.yaml)
- [Example scenarios](examples/README.md)
- [Integration tests and validated model matrix](integration-tests/README.md)
