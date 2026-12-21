import jsPDF from 'jspdf';
import autoTable from 'jspdf-autotable';
import type { BudgetReport, Itinerary, RealityReport } from '../types/api';
import { formatINR } from './format';

export function exportTripToPdf(params: {
  title: string;
  destination: string;
  startDate: string;
  endDate: string;
  travelers: number;
  itinerary: Itinerary;
  reality: RealityReport;
  budget: BudgetReport;
}): void {
  const { title, destination, startDate, endDate, travelers, itinerary, reality, budget } = params;
  const doc = new jsPDF();

  // Header
  doc.setFillColor(15, 118, 110);
  doc.rect(0, 0, 210, 28, 'F');
  doc.setTextColor(255, 255, 255);
  doc.setFontSize(18);
  doc.text('TripMind AI', 14, 12);
  doc.setFontSize(11);
  doc.text(`${title} (${destination})`, 14, 21);

  // Meta
  doc.setTextColor(17, 24, 39);
  doc.setFontSize(10);
  doc.text(`Dates: ${startDate} to ${endDate}   |   Travelers: ${travelers}`, 14, 36);
  doc.text(
    `Reality Score: ${reality.score}/100 (${reality.verdict.toUpperCase()})   |   Local Travel: ${reality.total_distance_km} km`,
    14,
    42
  );
  doc.setTextColor(180, 83, 9);
  doc.setFontSize(9);
  doc.text(
    'Note: All prices below are estimates (INR), not live quotes. Verify hours & bookings locally.',
    14,
    48
  );

  // Budget Summary Table
  autoTable(doc, {
    startY: 53,
    head: [['Budget Category', 'Estimated Cost (INR)']],
    body: [
      ['Accommodation (estimate)', formatINR(budget.breakdown.accommodation_inr)],
      ['Food (estimate)', formatINR(budget.breakdown.food_inr)],
      ['Intercity Transport (estimate)', formatINR(budget.breakdown.intercity_transport_inr)],
      ['Local Transport (estimate)', formatINR(budget.breakdown.local_transport_inr)],
      ['Activities (estimate)', formatINR(budget.breakdown.activities_inr)],
      ['Contingency Buffer (estimate)', formatINR(budget.breakdown.buffer_inr)],
      ['Total Estimated Cost', formatINR(budget.total_estimated_inr)],
      ['Per Person (estimate)', formatINR(budget.per_person_inr)],
    ],
    theme: 'striped',
    headStyles: { fillColor: [15, 118, 110] },
    styles: { fontSize: 9 },
  });

  // Day-wise schedule tables
  let currentY = (doc as unknown as { lastAutoTable?: { finalY: number } }).lastAutoTable?.finalY ?? 120;
  currentY += 10;

  itinerary.days.forEach((day) => {
    if (currentY > 245) {
      doc.addPage();
      currentY = 20;
    }
    doc.setTextColor(17, 24, 39);
    doc.setFontSize(12);
    doc.text(`Day ${day.day_number}: ${day.theme} (${day.date})`, 14, currentY);

    autoTable(doc, {
      startY: currentY + 3,
      head: [['Time', 'Activity', 'Category', 'Est. Cost', 'Source']],
      body: day.activities.map((a) => [
        `${a.start_time}-${a.end_time}`,
        a.name,
        a.category,
        `${formatINR(a.estimated_cost_inr)} (est)`,
        a.source === 'verified' ? 'Verified (OSM)' : 'AI Suggested',
      ]),
      theme: 'grid',
      headStyles: { fillColor: [30, 41, 59] },
      styles: { fontSize: 8.5, cellPadding: 2.5 },
    });

    currentY =
      ((doc as unknown as { lastAutoTable?: { finalY: number } }).lastAutoTable?.finalY ?? currentY) + 10;
  });

  const safeName = destination.toLowerCase().replace(/[^a-z0-9]+/g, '-');
  doc.save(`tripmind-${safeName}-itinerary.pdf`);
}
