
import { useEffect, useState } from "react";
import { HisXpDialog } from "@/components/clinic/HisPageFrame";
import {
  fetchOpenDeposits,
  readCardProfile,
  refundDeposit,
  type OpenDeposit,
} from "@/api/clinicApi";

type Props = {
  open: boolean;
  onClose: () => void;
  onDone?: () => void;
};

function roc(iso: string): string {
  const [y, m, d] = (iso || "").slice(0, 10).split("-");
  if (!y || !m || !d) return iso;
  return String(Number(y) - 1911) + "." + m + "." + d;
}

export function RefundDepositDialog({ open, onClose, onDone }: Props) {
  const [items, setItems] = useState<OpenDeposit[]>([]);
  const [picked, setPicked] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!open) return;
    setItems([]);
    setPicked("");
    setNote("");
    // The card in the reader is the only identity source; the selected queue row may be someone else.
    void onRead();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);

  async function load(idNo: string, cardName: string) {
    const who = cardName ? `讀到「${cardName}」的卡，` : "卡已讀到，";
    setBusy(true);
    setNote(`${who}正在查還沒退的押單…`);
    try {
      const res = await fetchOpenDeposits(idNo);
      setItems(res.items);
      setPicked(res.items.length === 1 ? res.items[0].encounterId : "");
      setNote(res.items.length ? "" : `${who}但沒有查到還沒退的押單。${res.since ? `只查 ${roc(res.since)} 以後，已經產過申報檔的月份不查。` : ""}`);
    } catch (e) {
      setItems([]);
      setNote(e instanceof Error ? e.message : "查不到押單");
    } finally {
      setBusy(false);
    }
  }

  const onRead = async () => {
    setBusy(true);
    setNote("正在讀卡，卡片先不要拔…");
    try {
      const card = await readCardProfile();
      const id = (card.profile?.idNo || "").trim().toUpperCase();
      if (id.length !== 10) {
        setNote(card.note || "讀不到健保卡身分證");
        return;
      }
      await load(id, (card.profile?.patientName || "").trim());
    } catch (e) {
      setNote(e instanceof Error ? e.message : "讀卡失敗");
    } finally {
      setBusy(false);
    }
  };

  const onRefund = async (cashBook: boolean) => {
    if (!picked) {
      setNote("請先選一筆押單");
      return;
    }
    setBusy(true);
    setNote("");
    try {
      const res = await refundDeposit(picked, cashBook);
      setNote(res.reason || "已退押");
      setItems((rows) => rows.filter((row) => row.encounterId !== picked));
      setPicked("");
      onDone?.();
    } catch (e) {
      setNote(e instanceof Error ? e.message : "沒有退押");
    } finally {
      setBusy(false);
    }
  };

  return (
    <HisXpDialog open={open} title="退押" onClose={onClose} width={560}>
      <div className="flex flex-col gap-2 text-[13px] text-black">
        <p>
          插入這位的健保卡。可以退當月的押金；上個月的申報檔還沒產出之前，上個月的也可以退。取到就醫序號後，押金用現金退回，算在今天的費用統計（還單）；選「不入現金帳」就不算。
        </p>
        <div className="flex gap-2">
          <button type="button" className="border px-3 py-1 font-bold" disabled={busy || !picked} onClick={() => void onRefund(true)}>
            入現金帳
          </button>
          <button type="button" className="border px-3 py-1" disabled={busy || !picked} onClick={() => void onRefund(false)}>
            不入現金帳
          </button>
          <button type="button" className="border px-3 py-1" onClick={onClose}>
            取消
          </button>
        </div>
        <table className="w-full border-collapse text-left">
          <thead>
            <tr>
              <th className="border px-1">看診日</th>
              <th className="border px-1">序</th>
              <th className="border px-1">病歷號</th>
              <th className="border px-1">姓名</th>
              <th className="border px-1">押金</th>
            </tr>
          </thead>
          <tbody>
            {items.map((row) => (
              <tr
                key={row.encounterId}
                className={picked === row.encounterId ? "bg-white" : undefined}
                onClick={() => setPicked(row.encounterId)}
              >
                <td className="border px-1">{roc(row.encounterDate)}</td>
                <td className="border px-1">{row.queueNumber}</td>
                <td className="border px-1">{row.chartNo}</td>
                <td className="border px-1">{row.name}</td>
                <td className="border px-1">{row.amount}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {note ? <p>{note}</p> : null}
      </div>
    </HisXpDialog>
  );
}
