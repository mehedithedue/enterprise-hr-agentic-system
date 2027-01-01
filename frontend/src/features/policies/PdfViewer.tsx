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

export default function PdfViewer({ url, startPage }: { url: string; startPage: number }) {
  const box = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(0);
  const [pages, setPages] = useState(0);
  const target = useRef<HTMLDivElement>(null);
  const drawn = useRef(new Set<number>());

  /** Goes to the start page once, when the pages above it have their real height. */
  function onDrawn(page: number) {
    if (startPage === 1 || page > startPage || drawn.current.size === startPage) return;
    drawn.current.add(page);
    if (drawn.current.size === startPage) target.current?.scrollIntoView();
  }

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
          <div key={index} ref={index + 1 === startPage ? target : undefined} className="scroll-mt-18 lg:scroll-mt-4">
            <Page
              pageNumber={index + 1}
              width={width || undefined}
              loading=""
              onRenderSuccess={() => onDrawn(index + 1)}
              className="w-fit overflow-hidden rounded-lg shadow-card"
            />
          </div>
        ))}
      </Document>
    </div>
  );
}
