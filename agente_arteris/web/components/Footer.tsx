export default function Footer() {
  return (
    <footer id="footer" className="mt-auto border-t border-[#D7D7D7] bg-white py-8">
      <div className="mx-auto flex max-w-[1280px] flex-col-reverse items-center gap-6 px-4 md:flex-row md:justify-between md:px-6">
        <p className="text-[11px] font-medium tracking-wide text-[#474f60]">
          © Copyright {new Date().getFullYear()} — Smart Sustainable Highways · BR-101/RJ
        </p>
        <ul className="flex flex-wrap justify-center gap-4 text-xs text-[#474f60]">
          <li>ML + XAI + IoT + ESG</li>
          <li>PRF · INMET · DNIT · OSM · ANTT</li>
        </ul>
      </div>
    </footer>
  );
}
