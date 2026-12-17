# Reflection

The workflow uses the model for language interpretation and Python for repeatable decisions. The first prompt exposed a gap in the evaluation. A student could receive the correct Cold label and still be asked for a project deadline. Measuring routing separately revealed that error. The second prompt defines non-buying intent explicitly.

Latency depends heavily on provider throttling. A retry can dominate the time spent on an otherwise short message. The [evaluation](EVALUATION.md) reports wall time and estimated token cost separately. The single-process lock simplifies replay safety but makes other leads wait during a slow request.

The strongest limitation is the small synthetic dataset. It covers expected failures and gives a repeatable demonstration, but five clearly Hot leads offer limited evidence about recall in production. The next useful experiment would be a held-out set of ambiguous buyer conversations rated independently by sales staff. Their corrections could guide threshold changes. A durable worker queue and authenticated calendar would be the next engineering priorities before live deployment.

