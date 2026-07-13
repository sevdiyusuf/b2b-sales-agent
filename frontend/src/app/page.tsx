import {
  getApplicationHealth,
  getDatabaseHealth,
} from "@/lib/api";

type StatusCardProps = {
  title: string;
  status: "ok" | "error";
  description: string;
};

function StatusCard({
  title,
  status,
  description,
}: StatusCardProps) {
  const isHealthy = status === "ok";

  return (
    <article className="rounded-2xl border border-zinc-200 bg-white p-6 shadow-sm">
      <div className="flex items-center justify-between gap-4">
        <h2 className="text-lg font-semibold text-zinc-950">{title}</h2>

        <span
          className={[
            "rounded-full px-3 py-1 text-sm font-medium",
            isHealthy
              ? "bg-emerald-100 text-emerald-800"
              : "bg-red-100 text-red-800",
          ].join(" ")}
        >
          {isHealthy ? "Çalışıyor" : "Hata"}
        </span>
      </div>

      <p className="mt-4 text-sm leading-6 text-zinc-600">
        {description}
      </p>
    </article>
  );
}

function ErrorView({ message }: { message: string }) {
  return (
    <main className="flex min-h-screen items-center justify-center bg-zinc-50 p-6">
      <section className="w-full max-w-xl rounded-2xl border border-red-200 bg-white p-8 shadow-sm">
        <p className="text-sm font-semibold uppercase tracking-wider text-red-700">
          Bağlantı hatası
        </p>

        <h1 className="mt-3 text-3xl font-bold text-zinc-950">
          Backend&apos;e ulaşılamadı
        </h1>

        <p className="mt-4 text-zinc-600">{message}</p>

        <p className="mt-5 font-mono text-sm text-zinc-500">
          FastAPI&apos;nin 127.0.0.1:8000 üzerinde çalıştığını kontrol et.
        </p>
      </section>
    </main>
  );
}

export default async function Home() {
  let applicationHealth;
  let databaseHealth;

  try {
    [applicationHealth, databaseHealth] = await Promise.all([
      getApplicationHealth(),
      getDatabaseHealth(),
    ]);
  } catch (error) {
    const message =
      error instanceof Error ? error.message : "Unknown frontend error";

    return <ErrorView message={message} />;
  }

  return (
    <main className="min-h-screen bg-zinc-50 px-6 py-16">
      <div className="mx-auto max-w-5xl">
        <p className="text-sm font-medium uppercase tracking-[0.2em] text-zinc-500">
          B2B Sales Agent
        </p>

        <h1 className="mt-3 text-4xl font-bold tracking-tight text-zinc-950">
          Sistem omurgası çalışıyor
        </h1>

        <p className="mt-4 max-w-2xl leading-7 text-zinc-600">
          Next.js, FastAPI ve PostgreSQL arasındaki ilk uçtan uca
          bağlantı başarıyla kuruldu.
        </p>

        <section className="mt-10 grid gap-5 md:grid-cols-2">
          <StatusCard
            title="FastAPI Backend"
            status={applicationHealth.status}
            description={`${applicationHealth.service} · ${applicationHealth.environment}`}
          />

          <StatusCard
            title="PostgreSQL"
            status={databaseHealth.status === "ready" ? "ok" : "error"}
            description={databaseHealth.message}
          />
        </section>

        <section className="mt-8 rounded-2xl bg-zinc-950 p-6 text-zinc-100">
          <p className="font-mono text-sm leading-7">
            Tarayıcı → Next.js → FastAPI → PostgreSQL → Geri cevap geldi.
          </p>
        </section>
      </div>
    </main>
  );
}
