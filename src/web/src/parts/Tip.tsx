import { CircleQuestionMark } from "lucide-react";
import { useId, useRef } from "react";
import { t } from "../i18n";

const WIDTH = 280;

/** A small question mark that explains one word. Opens on hover, focus and touch. */
export function Tip({ children }: { children: string }) {
  const id = useId();
  const button = useRef<HTMLButtonElement>(null);
  const bubble = useRef<HTMLSpanElement>(null);
  const show = () => {
    const [from, box] = [button.current!.getBoundingClientRect(), bubble.current!];
    if (box.matches(":popover-open")) return;
    box.showPopover(); // the top layer: never cut off by a card or a table
    const left = Math.min(from.left - 12, document.documentElement.clientWidth - WIDTH - 12);
    const below = from.bottom + 8 + box.offsetHeight < window.innerHeight;
    box.style.left = `${Math.max(12, left)}px`;
    box.style.top = `${below ? from.bottom + 8 : from.top - 8 - box.offsetHeight}px`;
  };
  const hide = () => {
    if (bubble.current?.matches(":popover-open")) bubble.current.hidePopover();
  };
  return (
    <span className="tip">
      <button
        ref={button}
        type="button"
        aria-label={t("Help")}
        aria-describedby={id}
        onPointerEnter={show}
        onPointerLeave={hide}
        onFocus={show}
        onBlur={hide}
        onClick={show}
        onKeyDown={(e) => e.key === "Escape" && hide()}
      >
        <CircleQuestionMark size={16} aria-hidden="true" />
      </button>
      <span ref={bubble} id={id} role="tooltip" popover="manual" style={{ width: WIDTH }}>
        {children}
      </span>
    </span>
  );
}
