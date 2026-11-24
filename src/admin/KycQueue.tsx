/**
 * SA5 (HU-38) — Cola de verificación KYC de los Mangalas.
 *
 * El SuperAdmin revisa lo que el autor entregó al activar su Estudio (W2): teléfono verificado con
 * código, cuenta bancaria y declaración jurada de originalidad. Solo puede aprobar si las tres están;
 * para rechazar escribe un motivo que el autor ve en "Mi perfil Mangala" (W2P) y en W6.
 * Sin KYC verificado no hay retiros (W6) ni se pagan solicitudes en SA1.
 */
import { type ReactNode, useEffect, useState } from "react";
import { Badge, Button, Icon } from "../components/ui";
import { type KycRow, decideKyc, describeApiError, fetchKycQueue } from "./adminApi";

type Filter = "PENDING" | "REJECTED" | "VERIFIED";

const FILTERS: { value: Filter; label: string }[] = [
  { value: "PENDING", label: "Por revisar" },
  { value: "REJECTED", label: "Rechazados" },
  { value: "VERIFIED", label: "Verificados" },
];

const STATUS: Record<KycRow["status"], { text: string; tone: "jade" | "gold" | "danger" }> = {
  PENDING: { text: "KYC en revisión", tone: "gold" },
  VERIFIED: { text: "KYC verificado", tone: "jade" },
  REJECTED: { text: "KYC rechazado", tone: "danger" },
};

function Check({ ok, children }: { ok: boolean; children: ReactNode }) {
  return (
    <li className={ok ? "ok" : "missing"}>
      <span aria-hidden="true">{ok ? "✓" : "✗"}</span>
      <span>
        {children}
        <span className="sr-only">{ok ? " (cumplido)" : " (falta)"}</span>
      </span>
    </li>
  );
}

export function KycQueue({
  notify,
  onDecided,
}: {
  notify: (msg: string, actionCode: string, target: string) => void;
  /** Recarga la tabla de usuarios y la bitácora. */
  onDecided: () => void;
}) {
  const [filter, setFilter] = useState<Filter>("PENDING");
  const [rows, setRows] = useState<KycRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notes, setNotes] = useState<Record<number, string>>({});
  const [busyId, setBusyId] = useState<number | null>(null);

  const load = async (which: Filter) => {
    setLoading(true);
    try {
      setRows(await fetchKycQueue(which));
      setError("");
    } catch (err) {
      setError(`No se pudo cargar la cola KYC: ${describeApiError(err)}`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load(filter);
  }, [filter]);

  const decide = async (row: KycRow, decision: "VERIFIED" | "REJECTED") => {
    const note = (notes[row.userId] ?? "").trim();
    if (decision === "REJECTED" && note.length < 10) {
      setError(`${row.penName}: explica el motivo del rechazo (mínimo 10 caracteres); el autor lo verá para corregirlo.`);
      return;
    }
    if (decision === "REJECTED" && row.status === "VERIFIED" &&
        !window.confirm(`¿Revocar el KYC de ${row.penName}? No podrá retirar ganancias hasta que lo vuelvas a aprobar.`)) {
      return;
    }
    setBusyId(row.userId);
    try {
      await decideKyc(row.userId, decision, note);
      notify(
        decision === "VERIFIED"
          ? `KYC de ${row.penName} aprobado: ya puede solicitar retiros.`
          : `KYC de ${row.penName} rechazado. Verá el motivo en su perfil.`,
        decision === "VERIFIED" ? "MANGALA_KYC_VERIFIED" : "MANGALA_KYC_REJECTED",
        row.penName,
      );
      setNotes((prev) => {
        const next = { ...prev };
        delete next[row.userId];
        return next;
      });
      await load(filter);
      onDecided();
    } catch (err) {
      setError(`No se pudo guardar la decisión sobre ${row.penName}: ${describeApiError(err)}`);
    } finally {
      setBusyId(null);
    }
  };

  return (
    <section className="card" style={{ marginBottom: "20px" }}>
      <div className="panel-title">
        <div>
          <small>VERIFICACIÓN DE IDENTIDAD Y COBRO (TABLA mangala_profiles)</small>
          <h2>Cola KYC de Mangalas</h2>
        </div>
        <Icon name="shield" />
      </div>

      <div className="mod-toolbar">
        <div className="mod-filter" role="group" aria-label="Filtrar perfiles por estado KYC">
          {FILTERS.map((f) => (
            <button
              key={f.value}
              type="button"
              className={filter === f.value ? "active" : ""}
              onClick={() => setFilter(f.value)}
            >
              {f.label}
            </button>
          ))}
        </div>
        <button type="button" className="mod-link" onClick={() => void load(filter)} disabled={loading}>
          <Icon name="refresh" size={14} /> Actualizar
        </button>
      </div>

      {error && (
        <p className="mod-error" role="alert">
          {error}
        </p>
      )}

      <div className="mod-queue">
        {loading && rows.length === 0 && <p className="mod-empty">Cargando perfiles…</p>}
        {!loading && rows.length === 0 && !error && (
          <p className="mod-empty">
            {filter === "PENDING"
              ? "No hay Mangalas esperando verificación. Aparecen aquí al activar su Estudio en W2."
              : "No hay perfiles en este estado."}
          </p>
        )}

        {rows.map((row) => {
          const status = STATUS[row.status];
          return (
            <article key={row.userId} className="mod-item">
              <div className="mod-item-head">
                <b>{row.penName}</b>
                <Badge tone={status.tone}>{status.text}</Badge>
                {row.userStatus !== "ACTIVE" && <Badge tone="danger">Cuenta {row.userStatus}</Badge>}
                <small>
                  {row.displayName} · @{row.username} · {row.email} · [{row.countryCode}] · {row.creatorRole} ·
                  Estudio activado el {row.activatedAt} · {row.worksCount}{" "}
                  {row.worksCount === 1 ? "obra" : "obras"}
                </small>
              </div>

              <ul className="kyc-checklist">
                <Check ok={row.checklist.phoneVerified}>
                  Teléfono verificado con código{row.checklist.phoneMasked ? ` (${row.checklist.phoneMasked})` : ""}
                </Check>
                <Check ok={row.checklist.bankRegistered}>Cuenta de cobro: {row.checklist.bankLabel}</Check>
                <Check ok={row.checklist.swornOriginality}>Declaración jurada de obra original</Check>
              </ul>

              {row.note && (
                <p className="mod-meta">
                  Última decisión{row.reviewedBy ? ` de ${row.reviewedBy}` : ""} ({row.reviewedAt}): «{row.note}»
                </p>
              )}

              <div className="mod-actions">
                <input
                  aria-label={`Motivo de la decisión KYC de ${row.penName}`}
                  placeholder={row.status === "VERIFIED" ? "Motivo para revocar" : "Motivo (obligatorio para rechazar)"}
                  maxLength={300}
                  value={notes[row.userId] ?? ""}
                  onChange={(e) => setNotes((prev) => ({ ...prev, [row.userId]: e.target.value }))}
                />
                {row.status !== "VERIFIED" && (
                  <Button primary disabled={!row.canVerify || busyId === row.userId} onClick={() => void decide(row, "VERIFIED")}>
                    <Icon name="shield" size={14} /> Aprobar KYC
                  </Button>
                )}
                {row.status !== "REJECTED" && (
                  <Button disabled={busyId === row.userId} onClick={() => void decide(row, "REJECTED")}>
                    <Icon name="ban" size={14} /> {row.status === "VERIFIED" ? "Revocar" : "Rechazar"}
                  </Button>
                )}
              </div>
              {row.status !== "VERIFIED" && !row.canVerify && (
                <p className="mod-meta">
                  Para aprobar falta:{" "}
                  {row.checklist.missing.length
                    ? row.checklist.missing.join(", ")
                    : row.userStatus !== "ACTIVE"
                      ? "reactivar la cuenta"
                      : "que lo revise otro SuperAdmin (es tu propio perfil)"}
                  .
                </p>
              )}
            </article>
          );
        })}
      </div>
    </section>
  );
}
