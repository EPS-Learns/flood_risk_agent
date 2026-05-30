"use client";

import { useCallback, useEffect, useRef, type RefObject } from "react";

const NEAR_BOTTOM_THRESHOLD_PX = 80;

type UseChatAutoScrollOptions = {
  messageCount: number;
  isLoading: boolean;
  /** Increment when the user sends a message to force scroll to bottom. */
  scrollNonce: number;
};

export function useChatAutoScroll(
  containerRef: RefObject<HTMLDivElement | null>,
  { messageCount, isLoading, scrollNonce }: UseChatAutoScrollOptions,
) {
  const isNearBottomRef = useRef(true);
  const prevScrollNonceRef = useRef(scrollNonce);

  const scrollToBottom = useCallback((behavior: ScrollBehavior = "auto") => {
    const el = containerRef.current;
    if (!el) return;

    if (behavior === "smooth") {
      el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
    } else {
      el.scrollTop = el.scrollHeight;
    }
  }, [containerRef]);

  const handleScroll = useCallback(() => {
    const el = containerRef.current;
    if (!el) return;

    const distanceFromBottom =
      el.scrollHeight - el.scrollTop - el.clientHeight;
    isNearBottomRef.current = distanceFromBottom <= NEAR_BOTTOM_THRESHOLD_PX;
  }, [containerRef]);

  useEffect(() => {
    const userJustSent = scrollNonce !== prevScrollNonceRef.current;
    prevScrollNonceRef.current = scrollNonce;

    const shouldScroll = userJustSent || isNearBottomRef.current;

    if (shouldScroll) {
      requestAnimationFrame(() => {
        scrollToBottom(userJustSent ? "smooth" : "auto");
      });
    }
  }, [messageCount, isLoading, scrollNonce, scrollToBottom]);

  return { handleScroll, scrollToBottom };
}
