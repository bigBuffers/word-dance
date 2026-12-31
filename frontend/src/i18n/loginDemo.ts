import { zh } from './zh';

export const loginDemo = {
  play: '继续自动切换',
  pause: '暂停自动切换',
  replay: (word: string) => '重播 ' + word + ' 的动作',
  up: {
    meaning: '向上',
    scene: zh.app.mascot + '坐着热气球，升上云端。',
    before: '', after: ' we go!', translation: '我们升空啦！',
  },
  jump: {
    meaning: '跳跃',
    scene: zh.app.mascot + '蹬地起跳，跃过小溪。',
    before: 'I ', after: ' over the stream.', translation: '我跳过小溪。',
  },
  cold: {
    meaning: '寒冷的',
    scene: '雪花飘落，' + zh.app.mascot + '裹紧围巾，冷得直发抖。',
    before: 'My ears are ', after: '!', translation: '我的耳朵好冷！',
  },
} as const;
