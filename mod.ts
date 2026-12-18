/**
 * Cấu hình để gọi TechAI.
 */
export interface TechAIConfig {
  /** Tên người dùng hoặc ứng dụng */
  name?: string;
}

/**
 * Đối tượng client của TechAI.
 */
export interface TechAIClient {
  /** Trả về lời chào */
  greet(): string;
}

/**
 * Hàm khởi đầu của @nc-ai/techai.
 */
export function createTechAI(config: TechAIConfig = {}): TechAIClient {
  const name = config.name ?? "User";

  return {
    greet(): string {
      return `Xin chào ${name}, @nc-ai/techai đã sẵn sàng!`;
    },
  };
}