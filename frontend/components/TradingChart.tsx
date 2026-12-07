"use client";

import { useEffect, useRef, useState } from "react";
import { createChart, ColorType, IChartApi, ISeriesApi, CandlestickSeries } from "lightweight-charts";

interface TradingChartProps {
  symbol: string;
  stopLoss?: number;
}

export default function TradingChart({ symbol, stopLoss }: TradingChartProps) {
  const chartContainerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ISeriesApi<"Candlestick"> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!chartContainerRef.current) return;

    const handleResize = () => {
      chartRef.current?.applyOptions({ width: chartContainerRef.current?.clientWidth });
    };

    // Estética Deep Premium Dark
    const chart = createChart(chartContainerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: "transparent" },
        textColor: "#94a3b8",
      },
      grid: {
        vertLines: { color: "rgba(255,255,255,0.05)" },
        horzLines: { color: "rgba(255,255,255,0.05)" },
      },
      width: chartContainerRef.current.clientWidth,
      height: 400,
    });

    chartRef.current = chart;

    // Series de Velas
    const candlestickSeries = chart.addSeries(CandlestickSeries, {
      upColor: "#10b981",
      downColor: "#f43f5e",
      borderVisible: false,
      wickUpColor: "#10b981",
      wickDownColor: "#f43f5e",
    });

    seriesRef.current = candlestickSeries;

    window.addEventListener("resize", handleResize);

    const fetchData = async () => {
      try {
        setLoading(true);
        // Formatear símbolo por si posee guiones o slashes ej: BTC-USDT o BTC/USDT -> BTCUSDT
        const formattedSymbol = symbol.replace(/[\/\-_]/g, ""); 
        
        // Data Fetching desde Binance
        const response = await fetch(`https://api.binance.com/api/v3/klines?symbol=${formattedSymbol}&interval=15m&limit=150`);
        if (!response.ok) {
          throw new Error(`Binance API error: ${response.statusText}`);
        }
        const data = await response.json();

        // Transformación de datos usando los índices correctos de la tupla devuelta por Binance
        const formattedData = data.map((d: any[]) => ({
          time: Math.floor(d[0] / 1000) as any, // Timestamp unix requerido por lightweight charts
          open: parseFloat(d[1]),
          high: parseFloat(d[2]),
          low: parseFloat(d[3]),
          close: parseFloat(d[4]),
        }));

        candlestickSeries.setData(formattedData);

        // Inyección de Riesgo (Línea de Stop Loss)
        if (stopLoss && stopLoss > 0) {
          candlestickSeries.createPriceLine({
            price: stopLoss,
            color: "#f59e0b", // Amber
            lineWidth: 2,
            lineStyle: 2,
            axisLabelVisible: true,
            title: "SL / Riesgo",
          });
        }

        chart.timeScale().fitContent();
      } catch (err: any) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    fetchData();

    return () => {
      window.removeEventListener("resize", handleResize);
      chart.remove(); // Limpieza destructiva para evitar fugas de memoria
    };
  }, [symbol, stopLoss]);

  return (
    <div className="relative w-full h-[400px] bg-[#0B0D0F] rounded-3xl overflow-hidden shadow-2xl border border-white/[0.05]">
      {loading && (
        <div className="absolute inset-0 flex items-center justify-center bg-[#0B0D0F]/80 z-10 backdrop-blur-sm">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-emerald-500"></div>
        </div>
      )}
      {error && (
        <div className="absolute inset-0 flex items-center justify-center bg-[#0B0D0F]/80 z-10">
          <span className="text-rose-500 font-medium font-mono text-sm">Fallo de Telemetría: {error}</span>
        </div>
      )}
      <div ref={chartContainerRef} className="w-full h-full" />
    </div>
  );
}
