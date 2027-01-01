import "@testing-library/jest-dom/vitest";
import { cleanup, configure } from "@testing-library/react";
import { afterEach } from "vitest";

afterEach(cleanup);

// Pages load on demand, and the first load can be slow on a busy computer.
configure({ asyncUtilTimeout: 8000 });

// jsdom does not implement these browser features.
window.scrollTo = () => {};
Element.prototype.scrollIntoView = () => {};
HTMLDialogElement.prototype.showModal ??= function showModal() { this.open = true; };
HTMLDialogElement.prototype.close ??= function close() { this.open = false; this.dispatchEvent(new Event("close")); };
globalThis.ResizeObserver ??= class { observe() {} unobserve() {} disconnect() {} };
