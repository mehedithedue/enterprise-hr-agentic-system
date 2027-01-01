import { useLayoutEffect, useRef, useState } from "react";

const NEAR = 40; // Pixels from the bottom that still count as the bottom

/** Keeps the newest text in view, until the person scrolls up to read something older. */
export function useFollow(content: unknown) {
  const ref = useRef<HTMLElement>(null);
  const lastTop = useRef(0);
  const [isFollowing, setFollowing] = useState(true);

  useLayoutEffect(() => {
    if (isFollowing && ref.current) ref.current.scrollTop = ref.current.scrollHeight;
  }, [content, isFollowing]);

  function onScroll() {
    const { scrollTop, scrollHeight, clientHeight } = ref.current!;
    if (scrollHeight - scrollTop - clientHeight < NEAR) setFollowing(true);
    // Only moving up is the person's choice. New text also leaves us above the bottom for a moment.
    else if (scrollTop < lastTop.current) setFollowing(false);
    lastTop.current = scrollTop;
  }

  return { ref, onScroll, isFollowing, follow: () => setFollowing(true) };
}
