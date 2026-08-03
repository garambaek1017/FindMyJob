import "./globals.css";

export const metadata = { title: "내 채용 레이더", description: "개인용 채용공고 모음" };

export default function RootLayout({ children }) {
  return <html lang="ko"><body>{children}</body></html>;
}

