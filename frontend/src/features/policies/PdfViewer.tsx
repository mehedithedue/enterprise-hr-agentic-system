import { useEffect, useRef, useState } from "react";
import { Document, Page, pdfjs } from "react-pdf";
import "react-pdf/dist/Page/AnnotationLayer.css";
import "react-pdf/dist/Page/TextLayer.css";

import { Loading } from "../../components/Messages";

// Reading a PDF is heavy work, so it runs outside the page's own thread.
pdfjs.GlobalWorkerOptions.workerSrc = new URL(
  "pdfjs-dist/build/pdf.worker.min.mjs",
  import.meta.url,
).toString();

export default function PdfViewer({ url }: { url: string }) {
  const box = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(0);
  const [pages, setPages] = useState(0);

  useEffect(() => {
    const fit = () => setWidth(Math.min(box.current?.clientWidth ?? 0, 900));
    fit();
    window.addEventListener("resize", fit);
    return () => window.removeEventListener("resize", fit);
  }, []);

  return (
    <div ref={box}>
      <Document
        file={url}
        loading={<Loading what="the PDF" />}
        error={<p role="alert">We couldn't show this PDF. Try the link above.</p>}
        onLoadSuccess={({ numPages }) => setPages(numPages)}
        className="space-y-4"
      >
        {Array.from({ length: pages }, (_, index) => (
          <Page
            key={index}
            pageNumber={index + 1}
            width={width || undefined}
            loading=""
            className="w-fit overflow-hidden rounded-lg shadow-card"
          />
        ))}
      </Document>
    </div>
  );
}
