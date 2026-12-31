import type { ComponentProps } from "react";

const styles = {
  primary: "bg-accent text-white hover:bg-accent-strong",
  secondary: "bg-card text-ink shadow-control hover:bg-raised",
  quiet: "text-ink-secondary hover:bg-raised hover:text-ink",
};

type Props = ComponentProps<"button"> & {
  look?: keyof typeof styles;
  size?: "normal" | "large";
};

export function Button({
  look = "primary",
  size = "normal",
  type = "button",
  className = "",
  ...rest
}: Props) {
  return (
    <button
      type={type}
      className={`inline-flex shrink-0 items-center justify-center gap-2 rounded-lg px-4 text-sm font-medium transition-[background-color,color,transform] duration-150 ease-out active:scale-[0.98] disabled:pointer-events-none disabled:opacity-60 ${
        size === "large" ? "h-11" : "h-9"
      } ${styles[look]} ${className}`}
      {...rest}
    />
  );
}
