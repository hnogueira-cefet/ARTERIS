import { CheckCircle2 } from "lucide-react";
import type { SegmentDetail } from "@/lib/api";

export default function SegmentPanel({ segment }: { segment: SegmentDetail | null }) {
  if (!segment) {
    return (
      <div className="card flex h-full items-center justify-center text-center text-[#474f60]">
        <p>Clique em um trecho no mapa para ver detalhes, sensores IoT e ROI.</p>
      </div>
    );
  }

  return (
    <div className="card h-full overflow-y-auto">
      <div className="mb-4 flex items-center gap-2">
        <span className="h-3 w-3 rounded-full" style={{ background: segment.cor }} />
        <h2 className="text-xl font-bold text-black">{segment.km_label}</h2>
      </div>

      <div className="mb-4 grid grid-cols-2 gap-3 text-sm">
        <div className="rounded-[5px] bg-white p-3">
          <p className="text-[#474f60]">Risco</p>
          <p className="font-semibold text-black">{segment.classe_label}</p>
        </div>
        <div className="rounded-[5px] bg-white p-3">
          <p className="text-[#474f60]">Prob. acidente grave</p>
          <p className="font-semibold text-red-700">{segment.prob_acidente_grave_pct}%</p>
        </div>
      </div>

      <div className="mb-4">
        <p className="mb-2 text-sm font-medium text-black">Motivos (ML + XAI)</p>
        <ul className="space-y-1 text-sm text-[#474f60]">
          {segment.motivos.map((m) => (
            <li key={m}>• {m}</li>
          ))}
        </ul>
      </div>

      <div className="mb-4">
        <p className="mb-2 text-sm font-medium text-black">Investimento sugerido</p>
        {segment.sensores.length === 0 ? (
          <p className="text-sm text-gray-500">Monitoramento passivo recomendado.</p>
        ) : (
          <ul className="space-y-2">
            {segment.sensores.map((s) => (
              <li key={s.tipo} className="flex items-center gap-2 text-sm text-arteris-green">
                <CheckCircle2 size={16} />
                {s.label} — R$ {s.custo_brl.toLocaleString("pt-BR")}
              </li>
            ))}
          </ul>
        )}
      </div>

      <div className="rounded-[5px] border border-arteris-green/30 bg-white p-3 text-sm">
        <p>
          <strong className="text-arteris-green">ROI estimado:</strong> {segment.roi_meses} meses
        </p>
        <p className="mt-1 text-[#474f60]">
          {segment.acidentes_ano} acidentes e {segment.mortos_ano} mortos no último ano ·
          degradação {segment.indice_degradacao}/100
        </p>
      </div>
    </div>
  );
}
