import "./globals.css";
export const metadata = {
  title: "NeuralCity | Urban intelligence",
  description:
    "A research workspace for urban intelligence, forecasting and simulation.",
};
export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
