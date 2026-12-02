/**
 * W6 · HU-08 — "Tu puntaje en el Torneo": desglose del puntaje oficial de cada obra del autor (o de su dupla)
 * con los pesos del reglamento: 40 % votos verificados (frente al líder de su edición), 35 % retención,
 * 15 % rating y 10 % evaluación editorial. Muestra la posición en la liga y si ya llega al mínimo de lectores
 * verificados que exige el torneo para poder ganar. La retención que cuenta es la ajustada (HU-21): con pocos
 * lectores se acerca a la media de la edición, para que 5 lectores al 100 % no le ganen a cientos.
 */
import { useEffect, useState } from "react";
import { fetchTournamentScore, type TournamentScoreEntry } from "../api/client";
import { Badge, Icon } from "../components/ui";

const LEAGUE: Record<string, string> = { NOVATOS: "Liga Novatos", SERIALIZADOS: "Liga Serializados", ABIERTA: "Liga Abierta" };

function Row({ label, weight, pct, value }: { label: string; weight: number; pct: number; value: string }) {
  const width = Math.max(0, Math.min(100, pct));
  return (
    <div className="score-row">
      <span>
        {label} <small className="block-muted">· {weight} %</small>
      </span>
      <div className="score-bar" aria-hidden="true">
        <span style={{ width: `${width}%` }} />
      </div>
      <b>{value}</b>
    </div>
  );
}

function Entry({ e, weights }: { e: TournamentScoreEntry; weights: Record<string, number> }) {
  const c = e.components;
  const status = e.is_winner ? (
    <Badge tone="gold">Ganadora</Badge>
  ) : e.is_disqualified ? (
    <Badge tone="danger">Descalificada</Badge>
  ) : e.tournament.status === "CLOSED" ? (
    <Badge tone="dark">Cerrado{e.final_rank ? ` · puesto ${e.final_rank}` : ""}</Badge>
  ) : (
    <Badge>{e.position ? `Puesto ${e.position} de ${e.competitors}` : "En curso"}</Badge>
  );
  return (
    <div className="score-entry">
      <div className="score-entry-head">
        <div>
          <b>{e.work.title}</b> {status}
          <small className="block-muted">
            {e.tournament.name}
            {e.tournament.name.includes(LEAGUE[e.tournament.league] ?? e.tournament.league)
              ? ""
              : ` · ${LEAGUE[e.tournament.league] ?? e.tournament.league}`}
          </small>
        </div>
        <span className="score-total">{e.final_score.toFixed(1)} / 100</span>
      </div>
      <div className="score-rows">
        <Row
          label="Votos verificados"
          weight={weights.votes}
          pct={c.votes_pct_of_leader}
          value={`${c.verified_votes} (líder: ${c.leader_votes})`}
        />
        <Row
          label="Retención"
          weight={weights.retention}
          pct={c.retention_adjusted}
          value={
            Math.round(c.retention_adjusted) === Math.round(c.retention_rate)
              ? `${c.retention_rate.toFixed(0)} %`
              : `${c.retention_adjusted.toFixed(0)} % (real ${c.retention_rate.toFixed(0)} %)`
          }
        />
        <Row label="Rating" weight={weights.rating} pct={(c.rating_avg / 5) * 100} value={`${c.rating_avg.toFixed(1)} ★`} />
        <Row
          label="Evaluación editorial"
          weight={weights.editorial}
          pct={c.editorial_score}
          value={`${c.editorial_score.toFixed(0)} / 100`}
        />
      </div>
      <small className="block-muted">
        {e.meets_min_readers
          ? `${e.verified_readers} lectores verificados: ya cumple el mínimo de ${e.tournament.min_verified_readers} para poder ganar.`
          : `${e.verified_readers} de ${e.tournament.min_verified_readers} lectores verificados que pide el torneo para poder ganar.`}
      </small>
    </div>
  );
}

export function TournamentScoreCard() {
  const [data, setData] = useState<{ weights: Record<string, number>; entries: TournamentScoreEntry[] } | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchTournamentScore()
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "No se pudo cargar tu puntaje."));
  }, []);

  return (
    <section className="card token-config">
      <div className="panel-title">
        <div>
          <small>TORNEO MENSUAL · PUNTAJE OFICIAL (HU-08)</small>
          <h2>Tu puntaje en el Torneo</h2>
        </div>
        <Icon name="trophy" />
      </div>
      <p className="block-muted">
        Puntaje = 40 % votos verificados + 35 % retención + 15 % rating + 10 % evaluación editorial. Los votos se comparan
        con la obra que más votos tiene en tu edición.
      </p>
      {error ? (
        <p className="block-muted">{error}</p>
      ) : !data ? (
        <p className="block-muted">Cargando…</p>
      ) : data.entries.length === 0 ? (
        <p className="block-muted">
          Ninguna de tus obras compite ahora. Inscríbela en el torneo del mes cuando esté publicada.
        </p>
      ) : (
        data.entries.map((e) => <Entry key={`${e.tournament.id}-${e.work.id}`} e={e} weights={data.weights} />)
      )}
    </section>
  );
}
