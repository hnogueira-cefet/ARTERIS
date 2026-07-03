import Image from "next/image";
import Link from "next/link";

const modules = [
  {
    href: "/dashboard",
    icon: "/icons/Centro_de_Controle_de_Operacoes_CCO.width-70.height-58.png",
    alt: "Dashboard ESG",
    label: "Dashboard Executivo ESG — KPIs estratégicos para diretoria",
  },
  {
    href: "/mapa",
    icon: "/icons/Cameras_de_Monitoramento.width-70.height-58.png",
    alt: "Mapa Inteligente",
    label: "Mapa Inteligente BR-101 — 65 segmentos coloridos por risco",
  },
  {
    href: "/riscos",
    icon: "/icons/painel.width-70.height-58.png",
    alt: "Predição de Riscos",
    label: "Predição de Riscos — ranking ML com explicabilidade SHAP",
  },
  {
    href: "/simulador",
    icon: "/icons/Bases_Operacionais.width-70.height-58.png",
    alt: "Simulador",
    label: "Simulador de Investimentos — impacto em acidentes e CO₂",
  },
  {
    href: "/esg",
    icon: "/icons/wi-fi.width-70.height-58.png",
    alt: "ESG & ODS",
    label: "ESG & ODS — metas sustentabilidade e indicadores",
  },
  {
    href: "/mapa",
    icon: "/icons/Postos_Gerais_de_Fiscalizacao.width-70.height-58.png",
    alt: "Sensores IoT",
    label: "Sensores IoT recomendados por trecho crítico",
  },
];

export default function ApresentacaoPage() {
  return (
    <div>
      <header className="mb-10 text-center">
        <p className="text-sm font-semibold uppercase tracking-widest text-arteris-green">
          Plataforma Corporativa
        </p>
        <h1 className="mt-3 text-4xl font-bold text-black md:text-5xl">
          Smart Sustainable <span className="gradient-text">Highways</span>
        </h1>
        <p className="mx-auto mt-4 max-w-2xl text-lg text-gray-600">
          Da coleta de dados oficiais à decisão de investimento em sensores IoT — com
          Machine Learning explicável e impacto ESG quantificado.
        </p>
        <div className="mt-6 flex flex-wrap justify-center gap-3 text-xs text-[#474f60]">
          {["PRF", "INMET", "DNIT", "OpenStreetMap", "ANTT"].map((f) => (
            <span key={f} className="rounded-full border border-[#d7d7d7] bg-white px-3 py-1">
              {f}
            </span>
          ))}
        </div>
      </header>

      <div className="mx-auto flex max-w-[1248px] flex-wrap justify-center gap-2">
        {modules.map(({ href, icon, alt, label }) => (
          <Link key={label} href={href} className="blocks-item group hover:bg-white">
            <Image src={icon} alt={alt} width={70} height={58} />
            <p className="blocks-item-content group-hover:text-arteris-green">{label}</p>
          </Link>
        ))}
      </div>

      <p className="mt-10 text-center text-sm text-[#474f60]">
        Use o ícone verde no canto inferior direito para perguntar ao Agente IA a qualquer momento.
      </p>
    </div>
  );
}
