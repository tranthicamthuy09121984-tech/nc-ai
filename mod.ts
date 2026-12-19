/** Phiên bản hiện tại của @nc-ai/techai. */
export const VERSION = "0.3.0";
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

/**
 * Thông tin một trò chơi trong menu "Chơi".
 */
export interface Mode {
  key: string;
  name: string;
  description: string;
  color: string;
}

/**
 * Một câu hỏi đố vui hoặc câu hỏi lập trình.
 */
export interface Question {
  q: string;
  a: string[];
  hint?: string;
}

/**
 * Một từ và manh mối cho trò "Đoán từ".
 */
export interface WordItem {
  word: string;
  clue: string;
}

/**
 * Thông tin ngoại hình của bạn đồng hành.
 */
export interface FriendSpec {
  name: string;
  kind: "bunny" | "bear" | "duck" | "frog" | "cat";
  body: string;
  edge: string;
  belly: string;
}

/**
 * Kết quả khi nộp một đáp án: đúng, sai còn lượt, hoặc sai hết lượt.
 */
export type QuizSubmitResult = "ok" | "again" | "fail";

/** Danh sách 5 trò chơi trong menu "Chơi". */
export const MODES: readonly Mode[] = [
  { key: "code", name: "Code", description: "Đố kiến thức lập trình", color: "#598cf2" },
  { key: "goat", name: "Bịt mắt bắt dê", description: "Nghe tiếng dê kêu rồi đi bắt nó", color: "#f2739f" },
  { key: "chase", name: "Đuổi bắt", description: "Pet chạy trốn, chạm chuột để bắt", color: "#f2a339" },
  { key: "riddle", name: "Đoán đố", description: "Giải các câu đố vui, câu đố mẹo", color: "#33b39e" },
  { key: "word", name: "Đoán từ", description: "Đoán từ bí ẩn từng chữ cái", color: "#a070e0" },
];

/** Bộ câu hỏi mặc định cho trò "Đoán đố". */
export const DEFAULT_QUESTIONS: readonly Question[] = [
  { q: "Cái gì đập không vỡ, xé không rách?", a: ["mặt nước", "nước", "giọt nước"], hint: "Bạn hay nhìn thấy nó ở ao, hồ" },
  { q: "Cái gì của bạn nhưng người khác dùng nhiều hơn bạn?", a: ["tên", "cái tên", "tên của bạn"] },
  { q: "Tháng nào có 28 ngày?", a: ["tất cả", "tất cả các tháng", "tháng nào cũng có"] },
  { q: "Cái gì luôn đến nhưng không bao giờ tới?", a: ["ngày mai", "mai"] },
  { q: "Cái gì có cổ mà không có đầu?", a: ["cái áo", "áo", "cái chai", "chai"] },
  { q: "Cái gì có 4 chân nhưng không biết đi?", a: ["cái bàn", "bàn", "cái ghế", "ghế", "cái giường", "giường"] },
  { q: "Cái gì bạn nghe được nhưng không thấy, không sờ được?", a: ["âm thanh", "tiếng", "giọng nói", "tiếng động"] },
  { q: "Cái gì bạn càng lấy đi thì nó càng lớn?", a: ["cái hố", "hố"] },
  { q: "7 x 8 = ?", a: ["56"] },
  { q: "Hành tinh lớn nhất trong Hệ Mặt Trời là gì?", a: ["sao mộc", "mộc tinh", "jupiter"] },
  { q: "Hoàn thành câu: Có công mài sắt, có ngày nên ...", a: ["kim"] },
];

/** Bộ câu hỏi cho trò "Code". */
export const CODE_QUESTIONS: readonly Question[] = [
  { q: "Ngôn ngữ nào dùng để tạo kiểu (màu sắc, bố cục) cho trang web?", a: ["css", "là css"] },
  { q: "Trong Python, hàm nào dùng để in ra màn hình?", a: ["print", "print()"] },
  { q: "Trong Python, hàm nào lấy độ dài của một danh sách?", a: ["len", "len()"] },
  { q: "Trong Python, print(2 ** 3) in ra số mấy?", a: ["8"], hint: "** là phép luỹ thừa" },
  { q: "Trong Python, kết quả của 10 // 3 là bao nhiêu?", a: ["3"], hint: "// là chia lấy phần nguyên" },
  { q: "Từ khoá nào dùng để khai báo một hàm trong Python?", a: ["def"] },
  { q: "Từ khoá nào dùng để lặp khi điều kiện còn đúng (Python)?", a: ["while"] },
  { q: "Thẻ HTML nào tạo liên kết (link)?", a: ["a", "<a>", "thẻ a"], hint: "Chỉ có 1 chữ cái" },
  { q: "HTML là viết tắt của HyperText Markup ... ?", a: ["language"] },
  { q: "Trong JavaScript, từ khoá nào khai báo biến không gán lại được?", a: ["const"] },
  { q: "Lệnh git nào dùng để tải một kho mã nguồn về máy?", a: ["git clone", "clone"] },
  { q: "Trong Python, kiểu dữ liệu của số 3.14 là gì?", a: ["float"] },
  { q: "Ký hiệu nào bắt đầu chú thích một dòng trong Python?", a: ["#", "dấu #", "dấu thăng"] },
  { q: "Trong Python, 'ab' * 3 cho kết quả gì?", a: ["ababab"] },
];

/** Danh sách từ cho trò "Đoán từ". */
export const WORDS: readonly WordItem[] = [
  { word: "con mèo", clue: "Con vật hay bắt chuột, kêu meo meo" },
  { word: "bàn phím", clue: "Thiết bị có nhiều phím để gõ chữ" },
  { word: "python", clue: "Tên ngôn ngữ lập trình có biểu tượng con rắn" },
  { word: "dưa hấu", clue: "Quả to, vỏ xanh, ruột đỏ, ăn mùa hè rất mát" },
  { word: "cầu vồng", clue: "Dải bảy màu xuất hiện sau cơn mưa" },
  { word: "máy tính", clue: "Thiết bị dùng để học, làm việc và chơi game" },
  { word: "con dê", clue: "Con vật có râu, kêu be he" },
  { word: "mặt trăng", clue: "Vệ tinh tự nhiên của Trái Đất" },
  { word: "hoa hướng dương", clue: "Loài hoa luôn quay về phía mặt trời" },
  { word: "trường học", clue: "Nơi có thầy cô và bạn bè" },
  { word: "chuột máy tính", clue: "Dùng tay di chuyển để trỏ trên màn hình" },
  { word: "lập trình", clue: "Việc viết code để ra lệnh cho máy tính" },
];

/** Câu khen ngợi khi trả lời đúng. */
export const PRAISE: readonly string[] = [
  "Giỏi quá!",
  "Chuẩn luôn!",
  "Đúng rồi, siêu thật!",
  "Bạn thông minh ghê!",
];

/** Lời thoại ngẫu nhiên của pet chính. */
export const PET_LINES: readonly string[] = [
  "Gõ nc -pet là có mình!",
  "Kéo mình đi chơi nè!",
  "Bấm Chơi để chọn trò nhé!",
  "</> hello world!",
  "Hôm nay bạn code chưa?",
  "Mình đang đi dạo nè.",
];

/** Lời thoại ngẫu nhiên của bạn đồng hành. */
export const FRIEND_LINES: readonly string[] = [
  "Chơi cùng mình đi!",
  "Hôm nay vui ghê!",
  "Bấm Chơi để chọn trò nè!",
  "Mình đói rồi...",
  "Code xong chưa?",
];

/** Danh sách bạn đồng hành. */
export const FRIENDS: readonly FriendSpec[] = [
  { name: "Bông", kind: "bunny", body: "#fff0f5", edge: "#e0a1b9", belly: "#ffe1ec" },
  { name: "Mít", kind: "bear", body: "#f4c26b", edge: "#b9822c", belly: "#ffe5b0" },
  { name: "Vịt Cam", kind: "duck", body: "#ffd84d", edge: "#c99a10", belly: "#fff3b0" },
  { name: "Ếch Xanh", kind: "frog", body: "#8fe388", edge: "#4aa845", belly: "#d8ffd3" },
  { name: "Mèo Mun", kind: "cat", body: "#8f8aa8", edge: "#4d4766", belly: "#b8b2d1" },
];

/** Loại bỏ các ký tự ngoài mặt phẳng BMP (ví dụ một số emoji). */
export function bmp(s: string): string {
  return Array.from(s)
    .filter((ch) => (ch.codePointAt(0) ?? 0) <= 0xffff)
    .join("");
}

/** Chuyển chuỗi tiếng Việt sang chữ thường không dấu. */
export function plain(s: string): string {
  return s
    .toLowerCase()
    .replace(/đ/g, "d")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "");
}

/** Chuẩn hoá đáp án: bỏ dấu, bỏ khoảng trắng và ký tự lạ. Ví dụ 'C#' -> 'csharp'. */
export function akey(s: string): string {
  return plain(s)
    .replace(/\+/g, "plus")
    .replace(/#/g, "sharp")
    .replace(/[^a-z0-9]/g, "");
}

/** Tạo gợi ý cho một câu hỏi. */
export function hintFor(item: Question): string {
  if (item.hint && item.hint.trim().length > 0) {
    return item.hint;
  }
  const letters = Array.from(item.a[0] ?? "").filter((c) => /[a-zA-Z0-9\p{L}]/u.test(c));
  const first = letters[0]?.toUpperCase() ?? "?";
  return `Đáp án có ${letters.length} ký tự, bắt đầu bằng '${first}'`;
}

/** Làm sáng một mã màu hex (#rrggbb) theo hệ số k (0..1). */
export function lighten(color: string, k: number = 0.28): string {
  const hex = color.slice(1);
  const r = parseInt(hex.slice(0, 2), 16);
  const g = parseInt(hex.slice(2, 4), 16);
  const b = parseInt(hex.slice(4, 6), 16);
  const toHex = (v: number): string =>
    Math.floor(v + (255 - v) * k)
      .toString(16)
      .padStart(2, "0");
  return `#${toHex(r)}${toHex(g)}${toHex(b)}`;
}

/** Pha trộn màu hex c1 -> c2 theo tỉ lệ k (0..1). */
export function mix(c1: string, c2: string, k: number): string {
  const a = [0, 2, 4].map((i) => parseInt(c1.slice(1 + i, 3 + i), 16));
  const b = [0, 2, 4].map((i) => parseInt(c2.slice(1 + i, 3 + i), 16));
  const toHex = (x: number, y: number): string =>
    Math.floor(x + (y - x) * k)
      .toString(16)
      .padStart(2, "0");
  return `#${toHex(a[0], b[0])}${toHex(a[1], b[1])}${toHex(a[2], b[2])}`;
}

/** Trộn ngẫu nhiên và lấy tối đa n phần tử từ một mảng. */
function sample<T>(arr: readonly T[], n: number): T[] {
  const copy = [...arr];
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy.slice(0, Math.min(n, copy.length));
}

/**
 * Luật chơi đố vui (không dính giao diện): 10 câu, mỗi câu được thử tối đa 2 lần.
 */
export class Quiz {
  public static readonly TRIES: number = 2;

  public items: Question[];
  public i: number = 0;
  public score: number = 0;
  public tries: number = 0;
  public hinted: boolean = false;
  public gain: number = 0;

  constructor(bank: readonly Question[], n: number = 10) {
    this.items = sample(bank, n);
  }

  public get current(): Question | null {
    return this.i < this.items.length ? this.items[this.i] : null;
  }

  public get done(): boolean {
    return this.i >= this.items.length;
  }

  public submit(text: string): QuizSubmitResult {
    const cur = this.current;
    if (!cur) return "fail";
    const k = akey(text);
    const valid = new Set(cur.a.map((x) => akey(x)));
    if (k && valid.has(k)) {
      this.gain = this.tries === 0 && !this.hinted ? 10 : 5;
      this.score += this.gain;
      return "ok";
    }
    this.tries += 1;
    return this.tries >= Quiz.TRIES ? "fail" : "again";
  }

  public next(): void {
    this.i += 1;
    this.tries = 0;
    this.hinted = false;
  }
}