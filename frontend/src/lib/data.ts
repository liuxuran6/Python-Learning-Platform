export interface LevelNode {
  id: number;
  title: string;
  subtitle: string;
  emoji: string;
  status: 'locked' | 'available' | 'current' | 'completed' | 'learn' | 'practice' | 'boss';
  type: 'learn' | 'practice' | 'boss';
  x: number;
  y: number;
  isHidden?: boolean;
}

export interface UserProgress {
  level: number;
  exp: number;
  expToNext: number;
  hearts: number;
  maxHearts: number;
  streak: number;
  gems: number;
}

export interface UserStats {
  totalDays: number;
  currentStreak: number;
  totalProblems: number;
  totalBosses: number;
  accuracy: number;
  totalTime: string;
}

export interface Level {
  id: number;
  title: string;
  subtitle: string;
  description: string;
  progress: number;
  objectives: string[];
  keyPoints: { title: string; content: string }[];
}

export interface CodeChallenge {
  id: string;
  title: string;
  description: string;
  initialCode: string;
  solution: string;
  hints: string[];
  output?: string;
}

export const userProgress: UserProgress = {
  level: 12,
  exp: 2450,
  expToNext: 3000,
  hearts: 5,
  maxHearts: 5,
  streak: 7,
  gems: 1280,
};

export const userStats: UserStats = {
  totalDays: 28,
  currentStreak: 7,
  totalProblems: 156,
  totalBosses: 8,
  accuracy: 87,
  totalTime: '42小时',
};

export const levelNodes: LevelNode[] = [
  { id: 1, title: 'Python入门', subtitle: '你好，Python', emoji: '🐍', status: 'completed', type: 'learn', x: 5, y: 88 },
  { id: 2, title: '变量练习', subtitle: '变量与数据类型', emoji: '📦', status: 'completed', type: 'practice', x: 17, y: 80 },
  { id: 3, title: '数据类型', subtitle: '认识各种数据', emoji: '🌲', status: 'completed', type: 'practice', x: 29, y: 73 },
  { id: 4, title: '条件语句', subtitle: 'if-else判断', emoji: '🔀', status: 'completed', type: 'learn', x: 41, y: 66 },
  { id: 5, title: '循环基础', subtitle: 'for与while', emoji: '🔄', status: 'completed', type: 'practice', x: 53, y: 59 },
  { id: 6, title: '循环进阶', subtitle: '嵌套与控制', emoji: '⚡', status: 'current', type: 'learn', x: 65, y: 52 },
  { id: 7, title: '循环Boss', subtitle: '循环综合挑战', emoji: '🐉', status: 'locked', type: 'boss', x: 50, y: 42 },
  { id: 8, title: '函数入门', subtitle: '定义与调用', emoji: '🏰', status: 'locked', type: 'learn', x: 72, y: 35 },
  { id: 9, title: '函数Boss', subtitle: '击败函数魔王', emoji: '👹', status: 'locked', type: 'boss', x: 60, y: 22 },
  { id: 10, title: '字符串工坊', subtitle: '玩转文字处理', emoji: '🔤', status: 'locked', type: 'learn', x: 80, y: 15 },
  { id: 11, title: '列表字典', subtitle: '容纳万千数据', emoji: '🏗️', status: 'locked', type: 'learn', x: 90, y: 25 },
  { id: 12, title: '数据结构Boss', subtitle: '征服数据要塞', emoji: '🐲', status: 'locked', type: 'boss', x: 85, y: 38 },
  { id: 13, title: '文件IO', subtitle: '读写文件', emoji: '📁', status: 'locked', type: 'learn', x: 92, y: 50 },
  { id: 14, title: '异常处理', subtitle: '优雅处理错误', emoji: '🛡️', status: 'locked', type: 'learn', x: 88, y: 62 },
  { id: 15, title: '模块与包', subtitle: '复用与封装', emoji: '🧩', status: 'locked', type: 'learn', x: 80, y: 73 },
  { id: 16, title: '面向对象', subtitle: '从入门到架构', emoji: '🏛️', status: 'locked', type: 'learn', x: 70, y: 82 },
  { id: 17, title: '终极Boss', subtitle: '编程大师试炼', emoji: '👑', status: 'locked', type: 'boss', x: 55, y: 88 },
];

export const currentLevel: Level = {
  id: 6,
  title: '循环基础',
  subtitle: 'for与while',
  description: '学习Python中的循环结构，掌握for循环和while循环的使用方法，理解循环控制语句break和continue的作用。',
  progress: 35,
  objectives: [
    '理解循环的概念和应用场景',
    '掌握for循环的基本语法',
    '掌握while循环的基本语法',
    '学会使用range()函数',
    '理解break和continue的区别',
  ],
  keyPoints: [
    { title: 'for循环', content: 'for循环用于遍历序列（如列表、元组、字符串）或其他可迭代对象。' },
    { title: 'while循环', content: 'while循环在条件为真时重复执行代码块，需要注意避免无限循环。' },
    { title: 'range()函数', content: 'range()生成整数序列，常用于指定循环次数，如range(5)生成0-4。' },
  ],
};

export const codeChallenge: CodeChallenge = {
  id: 'boss-1',
  title: '数字求和挑战',
  description: '编写一个程序，计算1到100之间所有偶数的和。',
  initialCode: `# 计算1到100之间所有偶数的和
total = 0

# 在下面编写你的代码



# 输出结果
print("1到100的偶数和为:", total)`,
  solution: `# 计算1到100之间所有偶数的和
total = 0

for i in range(2, 101, 2):
    total += i

print("1到100的偶数和为:", total)`,
  hints: [
    '提示1：使用for循环和range()函数',
    '提示2：range可以设置步长，如range(2, 101, 2)生成所有偶数',
    '提示3：使用+=运算符累加',
  ],
  output: '1到100的偶数和为: 2550',
};

export const practiceQuestions = [
  {
    id: 1,
    question: '以下哪个是Python中for循环的正确语法？',
    questionType: 'practice' as const,
    options: [
      'for (i = 0; i < 10; i++)',
      'for i in range(10):',
      'for i to 10:',
      'foreach i in 10:',
    ],
    correctIndex: 1,
    explanation: 'Python使用for...in...语法，range(10)生成0到9的整数序列。',
  },
  {
    id: 2,
    question: 'range(1, 10, 2)会生成哪些数字？',
    options: [
      '1, 2, 3, 4, 5, 6, 7, 8, 9',
      '1, 3, 5, 7, 9',
      '2, 4, 6, 8',
      '1, 10',
    ],
    correctIndex: 1,
    explanation: 'range(start, stop, step)从start开始，步长为step，不包含stop。',
  },
  {
    id: 3,
    question: 'break语句的作用是什么？',
    options: [
      '跳过当前循环的剩余语句，继续下一次循环',
      '立即终止整个循环',
      '暂停程序执行',
      '退出Python程序',
    ],
    correctIndex: 1,
    explanation: 'break用于立即终止当前所在的循环，continue用于跳过当前迭代。',
  },
];

export const learningContent = {
  sections: [
    {
      title: '什么是循环？',
      content: '循环是编程中最重要的概念之一。它允许我们重复执行一段代码多次，而不需要重复编写相同的代码。Python提供了两种主要的循环类型：for循环和while循环。',
      codeExample: null,
    },
    {
      title: 'for循环基础',
      content: 'for循环用于遍历一个序列（列表、元组、字符串）或可迭代对象。每次迭代，变量会被赋值为序列中的下一个元素。',
      codeExample: `# 遍历列表
fruits = ["苹果", "香蕉", "橙子"]
for fruit in fruits:
    print(fruit)

# 使用range()循环
for i in range(5):
    print("第", i, "次")`,
    },
    {
      title: 'while循环',
      content: 'while循环会在条件表达式为True时重复执行代码块。一定要确保循环条件最终会变为False，否则会造成无限循环。',
      codeExample: `# 计数到5
count = 1
while count <= 5:
    print(count)
    count += 1  # 不要忘记更新条件变量！`,
    },
    {
      title: '循环控制语句',
      content: 'Python提供了break和continue来控制循环的执行：break立即终止循环；continue跳过当前迭代，进入下一次循环。',
      codeExample: `# break示例：找到第一个偶数后停止
for i in range(1, 10):
    if i % 2 == 0:
        print("找到偶数:", i)
        break

# continue示例：跳过奇数
for i in range(1, 6):
    if i % 2 == 1:
        continue
    print(i, "是偶数")`,
    },
  ],
};
