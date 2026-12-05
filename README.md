# PackForge

PackForge places a batch of jobs on a heterogeneous fleet under several simultaneous resource constraints. It exposes the difference between a feasible layout and a layout proven to have minimum cost. The browser shows host utilization by dimension, job placement, eligible hosts and search status.

## Model

A host has a unique `id`, positive integer `cost_cents`, and a positive integer `capacity` for every named resource. A job has a unique `id`, nonnegative integer `demand` in those same dimensions, and at least one positive demand. Resources are unit labels selected by the scenario author; PackForge does not convert units.

Optional job fields:

- `allowed_hosts`: nonempty list of eligible host ids. Omit to allow all hosts. Unknown or repeated ids are rejected.
- `separation`: jobs with the same nonempty label must use different hosts. This is a hard constraint, not a preference. Omit or use an empty string for no separation constraint.

`resources` accepts 1–5 distinct names; `hosts` accepts 1–12 hosts; `jobs` accepts 1–18 jobs. Resource quantities and costs are bounded to 1,000,000. `node_limit` is an integer from 1 to 300,000 and defaults to 100,000. Costs are fictional cents per activated host for the whole batch, not rates or vendor prices. There is no time axis.

## Search semantics

The objective is lexicographic: minimize the sum of activated-host costs, then the number of activated hosts. Jobs are visited by increasing eligible-host count, decreasing normalized demand, then id. Candidate hosts prefer existing active capacity, then lower activation cost and id. Search enumerates feasible assignments with safe bounds: current objective cannot improve by opening more hosts, and remaining aggregate capacity must cover remaining demand in every dimension. Eligibility and separation are checked before each placement. The bounds cannot prove that aggregate capacity alone is sufficient.

| Status | Meaning |
| --- | --- |
| `optimal` | Search finished with a complete placement; objective proved optimal. |
| `feasible_limit` | Node budget ended after a complete placement was found; optimality unknown. |
| `infeasible` | Search exhausted or a job has no eligible host; no complete placement exists. |
| `unknown_limit` | Budget ended before a complete placement was found; feasibility unknown. |

The node count includes visited search states, including pruned states. Incomplete-search results never claim infeasibility. No placement is exported as a partial success. Candidate lists only represent per-job eligibility/capacity and do not promise that jobs can all coexist.

A mixed-fleet preset includes a memory-heavy job pinned to a compatible host and two workers that must be separated. A second preset demonstrates complementary CPU/memory shapes. Tests compare 60 small randomized instances against a separately implemented Cartesian-product oracle, including eligibility and separation.

## Run locally

Requires Python 3.12 or newer and a modern browser. There are no package downloads, third-party dependencies, API keys, external datasets or network services.

```sh
python3 -m unittest discover -s tests -v
python3 server.py
```

Open http://localhost:4412. To choose another port: `PORT=4512 python3 server.py`. The server listens only on loopback and fails normally if the port is occupied; it does not stop other processes. Stop it with Ctrl-C.

The browser starts with a bundled fictional preset. Edit the JSON and select **Run scenario**. Changing input, loading another preset or attempting an import clears the previous result and disables result export. Save input or export result as JSON to keep your work. Nothing is saved automatically on the server. Presets are in `presets.json`.

## Interface and API

- `GET /api/health`: project identity and health.
- `GET /api/presets`: named synthetic input examples.
- `POST /api/solve`: JSON scenario, maximum 1 MiB. Returns a deterministic JSON result or a 400 validation error. Oversized declared requests receive 413 before their body is read; clients sending the body eagerly can observe a closed upload connection.
- `/`, `/app.js`, `/style.css`: the self-contained browser interface. No other filesystem paths are served.

`engine.py` owns validation and calculations; `server.py` owns the HTTP adapter; `web/` owns editing and visualization; `tests/` contains domain and HTTP tests. Run the engine directly with `from engine import solve` and a decoded scenario object. Inputs are not mutated. Result ordering is deterministic for the same ordered input.

## Boundaries

This is a local planning prototype with bounded inputs, not a deployed multi-user service. There is no authentication, database, collaboration, live integration or automatic persistence. Input import/export is the persistence mechanism. The HTTP server has no job queue or wall-clock cancellation; model bounds and search-node bounds limit a request. Browser cancellation ignores obsolete responses but does not cancel a running server calculation. Browser verification is recorded separately from unit/API test evidence.

## Convenience launchers

From this directory, `./run.sh` starts this project and `./test.sh` runs its native test suite. These scripts change to their own directory, so they also work when invoked by absolute path.

## License

MIT. See `LICENSE`.
