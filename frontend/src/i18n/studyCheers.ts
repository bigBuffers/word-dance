export const studyCheers = {
  streak: (count: number) => count === 3 ? '连记 3 个！' : count === 5 ? '5 连，真棒！' : `连续 ${count} 个！`,
  complete: '和跳跳一起完成啦！',
} as const;
