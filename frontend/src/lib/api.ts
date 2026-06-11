import axios, { AxiosError } from "axios"
import type { AxiosInstance } from "axios"

const BACKEND_URL = import.meta.env.VITE_BACKEND_URL ?? "http://127.0.0.1:8000"

export const api: AxiosInstance = axios.create({
  baseURL: BACKEND_URL,
  timeout: 90_000,
  headers: { "Content-Type": "application/json" },
})

export class ChatError extends Error {
  readonly statusCode?: number

  constructor(message: string, statusCode?: number) {
    super(message)
    this.name = "ChatError"
    this.statusCode = statusCode
  }
}

export interface ChatPayload {
  message: string
  history?: Array<{ role: "user" | "assistant"; content: string }>
}

export async function sendMessage(
  content: string,
  history: Array<{ role: "user" | "assistant"; content: string }> = [],
): Promise<string> {
  try {
    const payload: ChatPayload = { message: content, history }
    const { data } = await api.post<{ response: string }>("/chat", payload)
    return data.response
  } catch (err) {
    if (err instanceof AxiosError) {
      const detail: string =
        err.response?.data?.detail ?? err.message ?? "Request failed"
      throw new ChatError(detail, err.response?.status)
    }
    throw new ChatError("An unexpected error occurred")
  }
}
