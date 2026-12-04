export type SseFrame = {
  id: string;
  event: string;
  data: string;
};

export type TicketNotice = {
  ticket_id: string;
  rfp_id?: string | null;
  client_name?: string;
  client_country?: string;
  program_type?: string;
  status?: string;
  created_at?: string;
};

export type ThresholdAlert = {
  id: string;
  location_id: string;
  kpi: string;
  value: number;
  threshold: number;
};

export function backoffMs(attempt: number): number {
  const step = Math.min(Math.max(attempt, 1), 6);
  return Math.min(1000 * 2 ** (step - 1), 30000);
}

export function consumeSseBuffer(buffer: string): { events: SseFrame[]; rest: string } {
  const parts = buffer.replace(/\r\n/g, "\n").split("\n\n");
  const rest = parts.pop() ?? "";
  const events: SseFrame[] = [];
  for (const part of parts) {
    let id = "";
    let event = "";
    const dataLines: string[] = [];
    for (const line of part.split("\n")) {
      if (!line || line.startsWith(":")) {
        continue;
      }
      if (line.startsWith("id:")) {
        id = line.slice(3).trim();
      } else if (line.startsWith("event:")) {
        event = line.slice(6).trim();
      } else if (line.startsWith("data:")) {
        dataLines.push(line.slice(5).trim());
      }
    }
    if (event && dataLines.length > 0) {
      events.push({ id, event, data: dataLines.join("\n") });
    }
  }
  return { events, rest };
}

export function insertTicket<T extends { ticket_id: string }>(tickets: T[], incoming: T): T[] {
  if (!incoming.ticket_id || tickets.some((ticket) => ticket.ticket_id === incoming.ticket_id)) {
    return tickets;
  }
  return [incoming, ...tickets];
}

export function insertAlert(alerts: ThresholdAlert[], incoming: ThresholdAlert): ThresholdAlert[] {
  if (!incoming.id || alerts.some((alert) => alert.id === incoming.id)) {
    return alerts;
  }
  return [incoming, ...alerts];
}
