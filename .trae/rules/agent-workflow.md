Repository Workflow

Before editing:

Inspect the directly affected files.
Inspect all directly affected files and the relevant fixtures, configuration,
and lifecycle files required to understand cross-layer behavior.
Keep the task scope narrow, but do not omit necessary context solely to limit file count.
Check existing naming and architectural conventions.
Do not repeatedly reopen the same unchanged file.

During editing:

Work on one narrowly scoped task.
Do not expand the task into additional sprint items.
Do not create a broad todo list.
Do not run terminal commands.
Do not run tests, Ruff, Alembic, npm, Git commit or Git tag operations.
Do not claim that tests passed unless the user supplied the successful output.
Do not continue automatically after the requested files are complete.

When blocked:

Retry a failed file or editing action at most once.
After a second failure, stop.
Report the exact failed operation and available error.
Do not repeat phrases such as “I will run the tests” without performing an actual supported action.

At completion, report:

changed files,
implemented behavior,
architectural decisions or deviations,
exact commands the user should run.

Do not mark an entire sprint complete. Report only the specific task completed in the current conversation.

Testing and Async Lifecycle

- Bir testin tek başına geçmesi, test suite'in doğru çalıştığını kanıtlamaz.
- Integration test görevlerinde ilgili conftest.py, pyproject.toml, database
  session/engine lifecycle ve gerekiyorsa application lifespan kodunu incele.
- Global AsyncEngine connection pool bağlantılarının event loop yaşam döngüsüne
  bağlı olduğunu dikkate al.
- Async resource'lar oluşturuldukları event loop kapanmadan temizlenmeli.
- HTTPX ASGITransport'ın application lifespan event'lerini otomatik
  çalıştırdığını varsayma.
- Test çalıştıramıyorsan başarı iddia etme; kullanıcıya sırasıyla hedef testi,
  integration suite'i ve full suite'i çalıştıracak komutları ver.
- İzole test sonucu ile full suite sonucu farklıysa test sırası, fixture scope,
  global state ve resource cleanup problemlerini araştır.