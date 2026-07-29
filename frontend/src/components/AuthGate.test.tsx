import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AuthGate } from "@/components/AuthGate";
import { apiUrl } from "@/lib/api";
import { initialData } from "@/lib/kanban";

const fetchMock = vi.fn();

beforeEach(() => {
  fetchMock.mockImplementation((url: string, options?: RequestInit) => {
    if (url === apiUrl("/api/auth/me")) return Promise.resolve({ ok: false });
    if (url === apiUrl("/api/auth/login")) {
      return Promise.resolve({ ok: !String(options?.body).includes("wrong") });
    }
    if (url === apiUrl("/api/board")) return Promise.resolve({ ok: true, json: async () => initialData });
    return Promise.resolve({ ok: false });
  });
  vi.stubGlobal("fetch", fetchMock);
});

describe("AuthGate", () => {
  it("shows the board after successful login", async () => {
    render(<AuthGate />);

    await userEvent.type(await screen.findByLabelText(/username/i), "user");
    await userEvent.type(screen.getByLabelText(/password/i), "password");
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));

    expect(await screen.findByText(/kanban studio/i)).toBeInTheDocument();
  });

  it("shows an error when the credentials are invalid", async () => {
    render(<AuthGate />);

    await userEvent.type(await screen.findByLabelText(/username/i), "wrong");
    await userEvent.type(screen.getByLabelText(/password/i), "value");
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));

    expect(screen.getByText(/invalid username or password/i)).toBeInTheDocument();
  });
});
