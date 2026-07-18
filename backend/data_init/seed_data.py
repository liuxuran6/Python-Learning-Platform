import json
from pathlib import Path
from sqlalchemy.orm import Session
from models import Lesson, Question, Video, LevelTemplate


LESSONS_DATA = [
    {
        "kp": "Python入门",
        "title": "Python入门 - 认识编程语言",
        "content": """Python是一门简单易学、功能强大的编程语言。它的语法简洁清晰，就像读英语一样自然。

Python可以用来做什么？
- Web网站开发（豆瓣、知乎都是用Python开发的）
- 数据分析与人工智能
- 自动化脚本（帮你处理重复的工作）
- 游戏开发

为什么选择Python作为第一门编程语言？
1. 语法简单，入门门槛低
2. 应用场景广泛
3. 社区活跃，遇到问题容易找到答案
4. 拥有丰富的第三方库""",
        "code_example": """# 这是你的第一个Python程序
print("Hello, World!")
print("你好，Python！")""",
        "sections": json.dumps([
            {"title": "什么是编程？", "content": "编程就是告诉计算机要做什么，用计算机能理解的语言写出指令。", "code_example": "# 指令示例\nprint('我在学习编程')"},
            {"title": "Python简介", "content": "Python由Guido van Rossum于1989年发明，名字来源于喜剧《Monty Python》。", "code_example": None}
        ], ensure_ascii=False)
    },
    {
        "kp": "变量",
        "title": "变量 - 存储数据的小盒子",
        "content": """变量就像一个贴了标签的盒子，你可以把数据放进去，需要的时候再取出来用。

在Python中创建变量非常简单，不需要声明类型，直接赋值即可：
变量名 = 值

变量命名规则：
- 只能包含字母、数字、下划线
- 不能以数字开头
- 区分大小写（name和Name是不同的变量）
- 不能使用Python关键字（如if、for、while等）

命名建议：使用有意义的英文单词，多个单词用下划线连接，如 student_name""",
        "code_example": """# 创建变量
name = "小明"
age = 18
height = 1.75
is_student = True

# 使用变量
print(name)
print("年龄:", age)
print("身高:", height)""",
        "sections": json.dumps([
            {"title": "变量是什么？", "content": "想象变量是一个盒子，你可以把东西（数据）放进去，给盒子起个名字（变量名），以后就可以通过名字找到盒子里的东西。", "code_example": "# 把字符串'小明'放进叫name的盒子\nname = '小明'"},
            {"title": "变量的赋值", "content": "使用=号给变量赋值，=左边是变量名，右边是要存储的值。", "code_example": "x = 10\ny = x + 5  # y现在是15"}
        ], ensure_ascii=False)
    },
    {
        "kp": "数据类型",
        "title": "数据类型 - 不同种类的数据",
        "content": """Python中有几种常用的基本数据类型：

1. 整数(int): 没有小数部分的数字，如 1, 100, -5
2. 浮点数(float): 带小数点的数字，如 3.14, 1.0, -0.5
3. 字符串(str): 用引号括起来的文本，如 "hello", '你好'
4. 布尔值(bool): 只有True和False两个值，表示真和假
5. 列表(list): 有序的集合，可以放多个值，如 [1, 2, 3]
6. 字典(dict): 键值对集合，如 {"name": "小明", "age": 18}

你可以用type()函数查看一个值的类型。""",
        "code_example": """# 不同数据类型示例
age = 18                # int
price = 9.9             # float
name = "Python"         # str
is_learning = True      # bool
scores = [90, 85, 95]   # list
person = {"name": "小明", "age": 18}  # dict

print(type(age))
print(type(price))
print(type(name))""",
        "sections": json.dumps([
            {"title": "数字类型", "content": "整数和浮点数都可以进行加减乘除等数学运算。", "code_example": "a = 10\nb = 3\nprint(a + b)  # 加法\nprint(a - b)  # 减法\nprint(a * b)  # 乘法\nprint(a / b)  # 除法"},
            {"title": "字符串", "content": "字符串是文本数据，可以用单引号或双引号括起来。", "code_example": "greeting = 'Hello'\nname = \"世界\"\nprint(greeting + ', ' + name)"}
        ], ensure_ascii=False)
    },
    {
        "kp": "条件语句",
        "title": "条件语句 - 让程序做判断",
        "content": """条件语句让程序可以根据不同情况做出不同的反应，就像我们生活中做决定一样：如果明天下雨，就带伞；否则就不带。

Python中使用if、elif、else来写条件语句：

if 条件1:
    条件1成立时执行
elif 条件2:
    条件2成立时执行
else:
    以上条件都不成立时执行

比较运算符：
== 等于
!= 不等于
> 大于
< 小于
>= 大于等于
<= 小于等于""",
        "code_example": """age = 18

if age >= 18:
    print("你是成年人")
elif age >= 12:
    print("你是青少年")
else:
    print("你是儿童")

# 判断奇偶
num = 7
if num % 2 == 0:
    print(f"{num}是偶数")
else:
    print(f"{num}是奇数")""",
        "sections": json.dumps([
            {"title": "if语句基础", "content": "if后面跟条件，条件为True时执行缩进的代码块。", "code_example": "score = 85\nif score >= 60:\n    print('及格了！')"},
            {"title": "if-else", "content": "else处理条件不满足的情况。", "code_example": "is_raining = False\nif is_raining:\n    print('带伞')\nelse:\n    print('不用带伞')"}
        ], ensure_ascii=False)
    },
    {
        "kp": "循环基础",
        "title": "循环基础 - 重复执行的魔法",
        "content": """循环让计算机帮我们重复做同样的事情，不用写很多遍相同的代码。

Python有两种主要的循环：
1. for循环：用来遍历序列（列表、字符串等），或者重复指定次数
2. while循环：只要条件满足就一直重复

range()函数常和for一起用：
- range(n): 生成0到n-1的数字
- range(a, b): 生成a到b-1的数字
- range(a, b, step): 每次间隔step""",
        "code_example": """# for循环：打印1到5
for i in range(1, 6):
    print(i)

# 遍历列表
fruits = ["苹果", "香蕉", "橙子"]
for fruit in fruits:
    print(f"我喜欢吃{fruit}")

# while循环：从1数到5
count = 1
while count <= 5:
    print(count)
    count = count + 1""",
        "sections": json.dumps([
            {"title": "for循环", "content": "for循环适合知道要循环多少次的情况。", "code_example": "# 打印3次Hello\nfor i in range(3):\n    print('Hello')"},
            {"title": "while循环", "content": "while循环适合不知道具体次数，只要条件满足就继续的情况。", "code_example": "# 猜数字游戏逻辑\nsecret = 7\nguess = 0\nwhile guess != secret:\n    guess = int(input('猜一个数: '))"}
        ], ensure_ascii=False)
    },
    {
        "kp": "循环进阶",
        "title": "循环进阶 - break和continue",
        "content": """在循环中，我们可以用两个关键字来控制循环的流程：

1. break: 立即跳出整个循环，不再继续
2. continue: 跳过当前这一次循环，直接开始下一次

循环也可以嵌套使用，比如在一个for循环里面再放一个for循环，常用来处理二维的数据。

使用循环时要注意避免死循环——如果条件永远是True，循环会一直运行下去！""",
        "code_example": """# break示例：找到第一个大于10的偶数就停止
for i in range(1, 20):
    if i > 10 and i % 2 == 0:
        print(f"找到了：{i}")
        break

# continue示例：只打印奇数
for i in range(1, 11):
    if i % 2 == 0:
        continue
    print(i)

# 嵌套循环：打印乘法表
for i in range(1, 4):
    for j in range(1, 4):
        print(f"{i}x{j}={i*j}", end="  ")
    print()""",
        "sections": json.dumps([
            {"title": "break语句", "content": "break用来提前退出循环，不管循环还有多少次没执行完。", "code_example": "# 找到5就退出\nfor num in [1, 3, 5, 7, 9]:\n    if num == 5:\n        print('找到5了！')\n        break\n    print(num)"},
            {"title": "continue语句", "content": "continue跳过当前这次循环剩下的代码，直接进入下一次循环。", "code_example": "# 跳过负数\nfor num in [1, -2, 3, -4, 5]:\n    if num < 0:\n        continue\n    print(num)"}
        ], ensure_ascii=False)
    },
    {
        "kp": "函数入门",
        "title": "函数入门 - 代码的积木块",
        "content": """函数是一段可以重复使用的代码块，就像积木一样，定义好之后可以随时拿来用。

定义函数用def关键字：
def 函数名(参数1, 参数2):
    函数体
    return 返回值

使用函数叫做"调用"，直接写函数名加括号就行。

函数的好处：
1. 代码复用：写一次，用多次
2. 模块化：把复杂问题拆成小函数
3. 易读：给函数起个好名字，代码一看就懂
4. 易维护：修改时只需要改函数里的代码""",
        "code_example": """# 定义一个打招呼的函数
def say_hello(name):
    print(f"你好，{name}！欢迎学习Python！")

# 调用函数
say_hello("小明")
say_hello("小红")

# 有返回值的函数
def add(a, b):
    result = a + b
    return result

sum_result = add(3, 5)
print(f"3 + 5 = {sum_result}")

# 计算圆的面积
import math
def circle_area(radius):
    return math.pi * radius * radius

print(f"半径为5的圆面积：{circle_area(5):.2f}")""",
        "sections": json.dumps([
            {"title": "定义和调用函数", "content": "def是define的缩写，告诉Python你要定义一个函数。", "code_example": "def greet():\n    print('Hello!')\n\ngreet()  # 调用函数"},
            {"title": "参数和返回值", "content": "参数是传给函数的信息，return把结果送回来。", "code_example": "def square(x):\n    return x * x\n\nresult = square(4)\nprint(result)  # 16"}
        ], ensure_ascii=False)
    },
    {
        "kp": "字符串与切片",
        "title": "字符串与切片 - 玩转文字处理",
        "content": """字符串是Python中最常用的数据类型之一。掌握字符串操作，你就能优雅地处理各种文字数据。

字符串的核心操作：
1. 索引：用 [n] 访问单个字符，从0开始
2. 切片：用 [start:end:step] 截取子串
3. 常用方法：upper()、lower()、strip()、replace()、split()、join()、find()、startswith()、endswith()
4. f-string格式化：f"名字是{name}，年龄是{age}"
5. len()函数获取字符串长度

切片的语法：[开始位置:结束位置:步长]
- 开始位置省略表示从头开始
- 结束位置省略表示到末尾
- 步长为负表示反向取值
- 索引可以为负数，-1表示最后一个字符""",
        "code_example": """# 字符串索引和切片
text = "Hello Python"
print(text[0])      # H
print(text[6])      # P
print(text[0:5])    # Hello
print(text[6:])     # Python
print(text[::-1])   # nohtyP olleH（反转）

# 常用字符串方法
name = "  Alice  "
print(name.strip())       # "Alice"（去空格）
print(name.upper())       # "  ALICE  "
print(name.replace("Alice", "Bob"))  # "  Bob  "

# f-string 格式化
age = 18
print(f"我叫{name.strip()}，今年{age}岁")

# split 和 join
words = "a,b,c".split(",")   # ['a', 'b', 'c']
print("-".join(words))        # "a-b-c\"""",
        "sections": json.dumps([
            {"title": "字符串索引", "content": "字符串中每个字符都有一个编号（索引），从0开始。用方括号[index]可以取出对应位置的字符。负数索引从右往左数，-1是最后一个字符。", "code_example": "s = 'Python'\nprint(s[0])   # P\nprint(s[-1])  # n\nprint(s[2])   # t"},
            {"title": "字符串切片", "content": "切片用于截取字符串的一部分。语法：[start:end:step]。start是开始位置（包含），end是结束位置（不包含），step是步长。", "code_example": "s = 'Hello World'\nprint(s[0:5])    # Hello\nprint(s[6:])     # World\nprint(s[::2])    # HloWrd\nprint(s[::-1])   # dlroW olleH"},
            {"title": "字符串常用方法", "content": "Python提供了丰富的字符串方法：upper()转大写、lower()转小写、strip()去空格、replace()替换、split()分割、join()连接、find()查找、startswith()/endswith()判断开头结尾。", "code_example": "s = '  hello python  '\nprint(s.strip())           # 'hello python'\nprint(s.upper())           # '  HELLO PYTHON  '\nprint('a,b,c'.split(','))  # ['a', 'b', 'c']\nprint('-'.join(['a','b']))  # 'a-b'"},
            {"title": "f-string格式化", "content": "f-string是Python 3.6+最推荐的字符串格式化方式。在字符串前加f，花括号内可以直接写变量或表达式。", "code_example": "name = '小明'\nscore = 95\nprint(f'{name}的成绩是{score}分')\nprint(f'明年他{score + 5}分')\n# 格式化数字\npi = 3.14159\nprint(f'π ≈ {pi:.2f}')  # 3.14"}
        ], ensure_ascii=False)
    },
    {
        "kp": "列表与字典",
        "title": "列表与字典 - 容纳万千数据",
        "content": """列表和字典是Python中最重要的两种容器类型，几乎所有程序都离不开它们。

列表（list）是有序的可变集合：
- 用方括号 [] 创建，如 [1, 2, 3]
- 支持索引和切片，操作和字符串类似
- 常用方法：append()添加、insert()插入、remove()删除、pop()弹出、sort()排序、reverse()反转
- 用 len() 获取长度
- 列表推导式：[表达式 for 变量 in 序列 if 条件]

字典（dict）是键值对的集合：
- 用花括号 {} 创建，如 {"name": "小明", "age": 18}
- 通过键访问值：dict["key"]
- 常用方法：keys()、values()、items()、get()、update()、pop()
- 键必须是不可变类型（字符串、数字、元组）

元组（tuple）是不可变的列表，用圆括号 () 创建。
集合（set）是不重复元素的集合，用花括号或 set() 创建。""",
        "code_example": """# 列表操作
fruits = ["苹果", "香蕉", "橙子"]
fruits.append("葡萄")       # 添加到末尾
fruits.insert(1, "草莓")    # 在索引1插入
print(fruits[0])            # 苹果
print(fruits[1:3])          # ['草莓', '香蕉']
fruits.remove("香蕉")        # 删除元素
print(len(fruits))          # 4

# 列表推导式
squares = [x**2 for x in range(1, 6)]  # [1, 4, 9, 16, 25]
evens = [x for x in range(10) if x % 2 == 0]  # [0, 2, 4, 6, 8]

# 字典操作
student = {"name": "小明", "age": 18, "score": 95}
print(student["name"])           # 小明
print(student.get("grade", "N/A"))  # N/A（键不存在时返回默认值）
student["grade"] = "A"           # 添加新键值对
for key, value in student.items():
    print(f"{key}: {value}")

# 元组和集合
point = (3, 4)           # 元组，不可修改
unique_nums = {1, 2, 2, 3, 3}  # {1, 2, 3}，自动去重""",
        "sections": json.dumps([
            {"title": "列表基础", "content": "列表是Python中最常用的容器，可以存放任意类型的数据。用方括号[]创建，元素之间用逗号分隔。", "code_example": "# 创建列表\nnumbers = [1, 2, 3, 4, 5]\nmixed = [1, 'hello', 3.14, True]\nempty = []  # 空列表\nprint(numbers[0])  # 1\nprint(numbers[-1]) # 5"},
            {"title": "列表的增删改查", "content": "列表支持动态添加、删除和修改元素。append()加末尾，insert()加指定位置，remove()删值，pop()弹索引，直接用索引赋值修改。", "code_example": "nums = [1, 2, 3]\nnums.append(4)      # [1,2,3,4]\nnums.insert(0, 0)   # [0,1,2,3,4]\nnums[2] = 99       # [0,1,99,3,4]\nnums.remove(99)     # [0,1,3,4]\npopped = nums.pop() # 4, nums变[0,1,3]"},
            {"title": "字典基础", "content": "字典存储键值对，每个键对应一个值。键必须唯一且不可变。通过键来访问值，比列表的索引访问更直观。", "code_example": "# 创建字典\nperson = {'name': '小红', 'age': 20}\nperson['city'] = '北京'  # 添加\nprint(person['name'])    # 小红\n# 安全访问\nprint(person.get('job', '未知'))  # 未知"},
            {"title": "列表推导式", "content": "列表推导式是Python的特色语法，可以在一行内生成列表，比for循环更简洁。", "code_example": "# 基本形式\nsquares = [x**2 for x in range(10)]\n# 带条件\nodds = [x for x in range(20) if x % 2 == 1]\n# 嵌套\npairs = [(x, y) for x in 'AB' for y in '12']\n# ['A1', 'A2', 'B1', 'B2']"}
        ], ensure_ascii=False)
    },
    {
        "kp": "文件IO",
        "title": "文件IO - 读写文件",
        "content": """文件操作让程序能够保存数据到磁盘，或者从磁盘读取数据。Python的文件操作非常简洁。

基本文件操作三步走：
1. 打开文件：open("文件名", "模式")
2. 读写操作：read()、write()、readlines()
3. 关闭文件：close()

打开模式：
- "r"：只读（默认），文件不存在会报错
- "w"：写入（覆盖），文件不存在则创建
- "a"：追加（在末尾添加），文件不存在则创建
- "r+"：读写
- 加"b"处理二进制文件，如"rb"、"wb"

推荐使用 with 语句，它会在代码块结束后自动关闭文件，即使发生异常也不会忘记关闭：
with open("file.txt", "r") as f:
    content = f.read()

常用方法：
- read()：读取全部内容
- readline()：读取一行
- readlines()：读取所有行，返回列表
- write()：写入字符串
- writelines()：写入多行""",
        "code_example": """# 写入文件
with open("test.txt", "w", encoding="utf-8") as f:
    f.write("第一行内容\\n")
    f.write("第二行内容\\n")

# 读取文件
with open("test.txt", "r", encoding="utf-8") as f:
    content = f.read()
    print(content)

# 逐行读取
with open("test.txt", "r", encoding="utf-8") as f:
    for line in f:
        print(line.strip())

# 读取所有行到列表
with open("test.txt", "r", encoding="utf-8") as f:
    lines = f.readlines()
    print(f"共{len(lines)}行")

# 追加写入
with open("test.txt", "a", encoding="utf-8") as f:
    f.write("这是追加的内容\\n\"""",
        "sections": json.dumps([
            {"title": "打开和关闭文件", "content": "open()函数用于打开文件，第一个参数是文件路径，第二个参数是打开模式。使用with语句可以自动管理文件的关闭。", "code_example": "# 传统方式（需要手动关闭）\nf = open('data.txt', 'r')\ncontent = f.read()\nf.close()\n\n# with方式（推荐，自动关闭）\nwith open('data.txt', 'r') as f:\n    content = f.read()"},
            {"title": "读取文件", "content": "read()一次性读取全部内容，readline()逐行读取，readlines()返回所有行的列表。对于大文件，推荐用for循环逐行读取。", "code_example": "# 逐行读取（推荐用于大文件）\nwith open('large.txt', 'r') as f:\n    for line in f:\n        print(line.strip())"},
            {"title": "写入文件", "content": "write()写入字符串，writelines()写入字符串列表。'w'模式会覆盖原文件，'a'模式在末尾追加。", "code_example": "# 写入多行\nlines = ['第一行\\n', '第二行\\n', '第三行\\n']\nwith open('output.txt', 'w') as f:\n    f.writelines(lines)"},
            {"title": "编码与路径", "content": "处理中文文件时要指定encoding='utf-8'。可以使用pathlib模块的Path对象来更优雅地处理文件路径。", "code_example": "from pathlib import Path\n\n# 创建Path对象\ndata_file = Path('data/info.txt')\n# 检查文件是否存在\nif data_file.exists():\n    with open(data_file, 'r', encoding='utf-8') as f:\n        print(f.read())"}
        ], ensure_ascii=False)
    },
    {
        "kp": "异常处理",
        "title": "异常处理 - 优雅地处理错误",
        "content": """程序在运行过程中难免会遇到错误。异常处理让程序在出错时不会崩溃，而是优雅地处理问题。

异常处理的基本结构：
try:
    # 可能出错的代码
except 异常类型:
    # 出错后的处理
else:
    # 没有出错时执行
finally:
    # 无论是否出错都会执行

常见异常类型：
- ValueError：值错误（如int("abc")）
- TypeError：类型错误（如"a" + 1）
- ZeroDivisionError：除以零
- FileNotFoundError：文件不存在
- KeyError：字典键不存在
- IndexError：列表索引超出范围
- AttributeError：属性不存在

捕获异常的最佳实践：
1. 只捕获你预想到的异常类型，不要用裸 except
2. 在 except 中给出有用的错误信息
3. finally 常用于释放资源（如关闭文件）
4. 可以用 raise 重新抛出异常""",
        "code_example": """# 基本异常处理
try:
    num = int(input("请输入一个数字: "))
    result = 100 / num
    print(f"100 / {num} = {result}")
except ValueError:
    print("输入的不是数字！")
except ZeroDivisionError:
    print("不能除以零！")
else:
    print("计算成功！")
finally:
    print("程序结束")

# 捕获多种异常
try:
    data = {"name": "小明"}
    print(data["age"])  # KeyError
except (KeyError, IndexError) as e:
    print(f"出错了：{type(e).__name__}: {e}")

# 获取异常信息
try:
    int("abc")
except ValueError as e:
    print(f"转换失败：{e}")""",
        "sections": json.dumps([
            {"title": "什么是异常？", "content": "异常是程序运行时发生的错误。Python遇到无法处理的错误时会抛出异常，如果没人捕获，程序就会崩溃退出。", "code_example": "# 不处理异常，程序崩溃\n# num = int('abc')  # ValueError\n\n# 处理异常，程序继续运行\ntry:\n    num = int('abc')\nexcept ValueError:\n    print('输入无效')"},
            {"title": "try-except-else-finally", "content": "try块放可能出错的代码，except捕获特定异常，else在没有异常时执行，finally始终执行。", "code_example": "try:\n    f = open('test.txt', 'r')\nexcept FileNotFoundError:\n    print('文件不存在，创建新文件')\n    f = open('test.txt', 'w')\nelse:\n    print('文件打开成功')\nfinally:\n    f.close()\n    print('文件已关闭')"},
            {"title": "常见异常类型", "content": "Python内置了多种异常类型，每种对应不同的错误场景。了解常见异常类型有助于写出更精准的错误处理。", "code_example": "# ValueError: 值错误\n# int('abc')\n\n# TypeError: 类型错误\n# 'hello' + 5\n\n# ZeroDivisionError: 除以零\n# 1 / 0\n\n# FileNotFoundError: 文件未找到\n# open('不存在的文件.txt')\n\n# KeyError: 键不存在\n# {'a': 1}['b']"},
            {"title": "自定义异常", "content": "可以通过继承Exception类来创建自定义异常，用于表达特定业务逻辑中的错误。", "code_example": "class ScoreError(Exception):\n    \"\"\"分数异常\"\"\"\n    pass\n\ndef check_score(score):\n    if score < 0 or score > 100:\n        raise ScoreError(f'分数{score}不在0-100范围内')\n    return score\n\ntry:\n    check_score(150)\nexcept ScoreError as e:\n    print(e)"}
        ], ensure_ascii=False)
    },
    {
        "kp": "模块与包",
        "title": "模块与包 - 复用与封装",
        "content": """模块和包是Python组织代码的方式，让你能复用别人写好的代码，也能把自己的代码组织得井井有条。

模块（module）就是一个 .py 文件：
- 每个Python文件都是一个模块
- 用 import 语句导入模块
- 导入后可以用 模块名.函数名() 的方式调用

导入方式：
1. import 模块名 —— 导入整个模块
2. from 模块名 import 函数名 —— 导入特定函数
3. from 模块名 import * —— 导入所有（不推荐）
4. import 模块名 as 别名 —— 给模块起别名

包（package）是一个包含 __init__.py 的文件夹：
- 把相关模块组织在一起
- 可以有多层嵌套
- __init__.py 可以是空文件，也可以写初始化代码

常用标准库：
- math：数学运算
- random：随机数
- datetime：日期时间
- os：操作系统接口
- json：JSON数据处理
- re：正则表达式

pip是Python的包管理工具，用来安装第三方库：
pip install 包名""",
        "code_example": """# 导入整个模块
import math
print(math.sqrt(16))  # 4.0
print(math.pi)        # 3.14159...

# 导入特定函数
from random import randint, choice
print(randint(1, 10))              # 1到10的随机整数
print(choice(['苹果', '香蕉', '橙子']))  # 随机选一个

# 给模块起别名
import datetime as dt
now = dt.datetime.now()
print(now.strftime("%Y-%m-%d %H:%M"))

# 导入整个模块（不推荐）
from math import *
print(sin(pi/2))  # 1.0

# 创建自己的模块
# 假设有一个 myutils.py 文件，里面定义了 add 函数
# from myutils import add""",
        "sections": json.dumps([
            {"title": "什么是模块？", "content": "模块就是一个.py文件，里面可以定义函数、类和变量。通过import导入后，就可以使用其中的功能。", "code_example": "# 假设有一个文件 calculator.py\n# def add(a, b):\n#     return a + b\n\n# 在另一个文件中导入\n# import calculator\n# print(calculator.add(3, 5))  # 8"},
            {"title": "import的四种方式", "content": "Python提供了多种导入方式：import全导入、from...import部分导入、as别名、from...import *全导入（不推荐，会污染命名空间）。", "code_example": "import math                # 方式1\nfrom math import sqrt      # 方式2\nimport numpy as np         # 方式3\n# from math import *       # 方式4（不推荐）"},
            {"title": "常用标准库概览", "content": "Python自带丰富的标准库。math做数学运算，random生成随机数，datetime处理日期时间，os操作文件系统，json处理JSON数据。", "code_example": "import random, json, os\n\n# random\nprint(random.randint(1, 100))\n\n# json\ndata = {'name': '小明', 'age': 18}\njson_str = json.dumps(data, ensure_ascii=False)\nprint(json_str)\n\n# os\nprint(os.getcwd())  # 当前工作目录"},
            {"title": "pip安装第三方包", "content": "pip是Python的包管理工具。在终端中运行 pip install 包名 即可安装。常用的第三方包：requests（网络请求）、numpy（科学计算）、pandas（数据分析）。", "code_example": "# 在终端中运行（不是Python代码）\n# pip install requests\n# pip install numpy pandas\n\n# 安装后在代码中导入使用\n# import requests\n# response = requests.get('https://api.example.com')"}
        ], ensure_ascii=False)
    },
    {
        "kp": "面向对象基础",
        "title": "面向对象基础 - 从入门到架构",
        "content": """面向对象编程（OOP）是一种编程范式，把数据和操作数据的方法封装在一起，形成"对象"。

类（class）是对象的蓝图，对象是类的实例。

定义类：
class 类名:
    def __init__(self, 参数):
        self.属性 = 参数

    def 方法(self):
        pass

核心概念：
1. 封装：把数据和操作打包在一起，隐藏内部细节
2. 继承：子类可以继承父类的属性和方法，实现代码复用
3. 多态：不同类的对象可以通过相同的接口调用，表现出不同的行为

__init__ 是构造方法，创建对象时自动调用。self 代表实例本身，必须是方法的第一个参数。

类属性 vs 实例属性：
- 类属性：属于类本身，所有实例共享
- 实例属性：属于每个实例，互不影响

访问控制（约定）：
- _name：约定为"保护"属性，不推荐外部访问
- __name：名称改写，更难从外部访问
- __str__：定义 print(对象) 的输出
- __repr__：定义对象的"官方"字符串表示""",
        "code_example": """# 定义一个简单的类
class Dog:
    species = "犬科"  # 类属性，所有实例共享

    def __init__(self, name, age):
        self.name = name  # 实例属性
        self.age = age

    def bark(self):
        return f"{self.name}说：汪汪！"

    def __str__(self):
        return f"{self.name}（{self.age}岁）"

# 创建对象
dog1 = Dog("旺财", 3)
dog2 = Dog("小白", 1)

print(dog1.bark())    # 旺财说：汪汪！
print(dog2)           # 小白（1岁）
print(dog1.species)   # 犬科

# 继承
class Puppy(Dog):
    def __init__(self, name, age, toy):
        super().__init__(name, age)  # 调用父类构造方法
        self.toy = toy

    def bark(self):  # 重写父类方法
        return f"{self.name}小声说：汪~"

    def play(self):
        return f"{self.name}在玩{self.toy}"

puppy = Puppy("小黄", 0.5, "球")
print(puppy.bark())   # 小黄小声说：汪~
print(puppy.play())   # 小黄在玩球""",
        "sections": json.dumps([
            {"title": "类和对象", "content": "类是创建对象的模板，定义了对象的属性和行为。对象是类的具体实例。用class关键字定义类，用类名()创建对象。", "code_example": "class Student:\n    def __init__(self, name, grade):\n        self.name = name\n        self.grade = grade\n\ns1 = Student('小明', '三年级')\nprint(s1.name)  # 小明"},
            {"title": "__init__构造方法和self", "content": "__init__是初始化方法，创建对象时自动调用。self是实例本身的引用，通过self可以访问实例的属性和方法。", "code_example": "class Book:\n    def __init__(self, title, author):\n        self.title = title\n        self.author = author\n        self.is_borrowed = False\n\nbook = Book('Python入门', '张三')\nprint(book.title)  # Python入门"},
            {"title": "继承", "content": "继承让子类自动获得父类的所有属性和方法。使用super()调用父类的方法。子类可以重写父类的方法，实现多态。", "code_example": "class Animal:\n    def __init__(self, name):\n        self.name = name\n    def speak(self):\n        return '...'\n\nclass Cat(Animal):\n    def speak(self):\n        return f'{self.name}说：喵~'\n\ncat = Cat('小花')\nprint(cat.speak())  # 小花说：喵~"},
            {"title": "封装与属性保护", "content": "Python通过命名约定来实现封装。单下划线_开头表示'受保护的'，双下划线__开头会触发名称改写机制。提供getter/setter方法来控制属性访问。", "code_example": "class BankAccount:\n    def __init__(self, owner, balance):\n        self.owner = owner\n        self.__balance = balance  # 私有属性\n    \n    def deposit(self, amount):\n        if amount > 0:\n            self.__balance += amount\n    \n    def get_balance(self):\n        return self.__balance\n\nacc = BankAccount('小明', 1000)\nacc.deposit(500)\nprint(acc.get_balance())  # 1500"}
        ], ensure_ascii=False)
    }
]


QUESTIONS_DATA = [
    {"kp": "Python入门", "difficulty": "beginner", "question_type": "practice", "question": "Python中用来输出内容的函数是？", "options": json.dumps(["A. input()", "B. print()", "C. output()", "D. write()"]), "answer": "1", "explanation": "print()是Python中用于输出内容到控制台的内置函数。input()用于接收用户输入。", "hints": json.dumps(["想想哪个单词是'打印'的意思", "我们写的第一个程序用的就是这个函数"])},
    {"kp": "Python入门", "difficulty": "beginner", "question_type": "practice", "question": "Python源文件的扩展名通常是？", "options": json.dumps(["A. .java", "B. .py", "C. .txt", "D. .python"]), "answer": "1", "explanation": "Python源文件通常使用.py作为扩展名，.java是Java文件，.txt是普通文本文件。", "hints": json.dumps(["是Python的缩写", "取前两个字母"])},
    {"kp": "Python入门", "difficulty": "beginner", "question_type": "practice", "question": "以下哪个不是Python的特点？", "options": json.dumps(["A. 语法简单", "B. 应用广泛", "C. 必须先编译才能运行", "D. 有丰富的第三方库"]), "answer": "2", "explanation": "Python是解释型语言，不需要预先编译，可以直接运行，这也是它简单易用的原因之一。", "hints": json.dumps(["Python是解释型语言", "C语言需要编译，Python不需要"])},

    {"kp": "变量", "difficulty": "beginner", "question_type": "practice", "question": "以下哪个变量名是合法的？", "options": json.dumps(["A. 1name", "B. my-age", "C. student_name", "D. class"]), "answer": "2", "explanation": "变量名不能以数字开头，不能包含减号，不能使用关键字。class是Python关键字。student_name使用下划线连接是合法的。", "hints": json.dumps(["不能以数字开头", "下划线是允许的", "关键字不能用作变量名"])},
    {"kp": "变量", "difficulty": "beginner", "question_type": "practice", "question": "执行 x = 5; x = x + 3 后，x的值是？", "options": json.dumps(["A. 5", "B. 3", "C. 8", "D. 报错"]), "answer": "2", "explanation": "x一开始是5，x = x + 3把x+3的结果8重新赋值给x，所以x变成8。", "hints": json.dumps(["先算右边的x+3", "=是赋值，不是相等"])},
    {"kp": "变量", "difficulty": "beginner", "question_type": "practice", "question": "在Python中，给变量赋值使用哪个符号？", "options": json.dumps(["A. ==", "B. =", "C. :=", "D. <-"]), "answer": "1", "explanation": "单等号=是赋值运算符，双等号==才是比较是否相等。", "hints": json.dumps(["一个等号是赋值", "两个等号才是比较"])},

    {"kp": "数据类型", "difficulty": "beginner", "question_type": "practice", "question": "type(3.14)的结果是什么类型？", "options": json.dumps(["A. int", "B. str", "C. float", "D. bool"]), "answer": "2", "explanation": "3.14带有小数点，是浮点数类型float。整数是int，字符串是str，布尔值是bool。", "hints": json.dumps(["带小数点的数字是什么类型？", "float就是浮点数的意思"])},
    {"kp": "数据类型", "difficulty": "beginner", "question_type": "practice", "question": "以下哪个是布尔值？", "options": json.dumps(["A. 'True'", "B. True", "C. 1", "D. 'false'"]), "answer": "1", "explanation": "布尔值只有True和False两个，首字母大写且不加引号。加了引号的是字符串，不是布尔值。", "hints": json.dumps(["不加引号", "首字母大写", "只有两个取值"])},
    {"kp": "数据类型", "difficulty": "beginner", "question_type": "practice", "question": "在Python中，列表使用什么括号？", "options": json.dumps(["A. ()小括号", "B. {}花括号", "C. []方括号", "D. <>尖括号"]), "answer": "2", "explanation": "列表list使用方括号[]，元组用小括号()，字典用花括号{}。", "hints": json.dumps(["想想[1,2,3]是什么", "方括号是list"])},

    {"kp": "条件语句", "difficulty": "beginner", "question_type": "practice", "question": "判断两个值是否相等应该用哪个运算符？", "options": json.dumps(["A. =", "B. ==", "C. !=", "D. ->"]), "answer": "1", "explanation": "==用于比较两个值是否相等，=是赋值运算符，!=是不等于。", "hints": json.dumps(["比较相等要用两个等号", "一个等号是赋值"])},
    {"kp": "条件语句", "difficulty": "beginner", "question_type": "practice", "question": "if语句块中的代码必须怎样？", "options": json.dumps(["A. 用花括号括起来", "B. 缩进对齐", "C. 用分号结尾", "D. 写在同一行"],), "answer": "1", "explanation": "Python使用缩进来表示代码块，同一级别的代码要保持相同的缩进，通常是4个空格。", "hints": json.dumps(["Python靠缩进识别代码块", "不是花括号哦"])},
    {"kp": "条件语句", "difficulty": "beginner", "question_type": "practice", "question": "x=5，执行 if x > 3: print('大') 会输出什么？", "options": json.dumps(["A. 大", "B. 小", "C. 什么都不输出", "D. 报错"]), "answer": "0", "explanation": "x=5大于3，条件成立，所以会执行print('大')，输出'大'。", "hints": json.dumps(["5是不是大于3？", "条件成立就执行里面的代码"])},

    {"kp": "循环基础", "difficulty": "beginner", "question_type": "practice", "question": "for i in range(3): 会循环几次？", "options": json.dumps(["A. 2次", "B. 3次", "C. 4次", "D. 0次"]), "answer": "1", "explanation": "range(3)生成0,1,2三个数，所以循环会执行3次，i依次取0、1、2。", "hints": json.dumps(["range(n)是从0到n-1", "数一下0,1,2有几个数"])},
    {"kp": "循环基础", "difficulty": "beginner", "question_type": "practice", "question": "哪个循环适合在条件满足时一直重复？", "options": json.dumps(["A. for", "B. while", "C. if", "D. def"]), "answer": "1", "explanation": "while循环只要条件为True就一直重复执行，适合不知道具体循环次数的情况。for适合知道次数的循环。", "hints": json.dumps(["这个单词是'当...的时候'的意思", "当条件成立就继续"])},
    {"kp": "循环基础", "difficulty": "beginner", "question_type": "practice", "question": "range(1, 5)生成哪些数字？", "options": json.dumps(["A. 1,2,3,4,5", "B. 1,2,3,4", "C. 0,1,2,3,4", "D. 0,1,2,3"]), "answer": "1", "explanation": "range(a,b)从a开始，到b之前结束，包含a但不包含b。所以range(1,5)是1,2,3,4。", "hints": json.dumps(["包含开头，不包含结尾", "从1开始，到5之前停止"])},

    {"kp": "循环进阶", "difficulty": "intermediate", "question_type": "practice", "question": "break关键字在循环中的作用是？", "options": json.dumps(["A. 跳过本次循环", "B. 立即退出整个循环", "C. 暂停程序", "D. 重新开始循环"]), "answer": "1", "explanation": "break会立即终止整个循环，continue才是跳过本次循环继续下一次。", "hints": json.dumps(["break是'打破'循环", "直接跳出，不再继续"])},
    {"kp": "循环进阶", "difficulty": "intermediate", "question_type": "practice", "question": "continue关键字的作用是？", "options": json.dumps(["A. 结束整个循环", "B. 跳过当前这次，继续下一次循环", "C. 返回函数结果", "D. 什么都不做"]), "answer": "1", "explanation": "continue跳过本次循环剩余的代码，直接进入下一轮循环判断。break才是结束整个循环。", "hints": json.dumps(["continue是'继续'的意思", "这次就算了，下次继续"])},
    {"kp": "循环进阶", "difficulty": "intermediate", "question_type": "boss", "question": "以下代码输出什么？\nfor i in range(5):\n    if i == 3:\n        break\n    print(i, end=' ')", "options": json.dumps(["A. 0 1 2 3 4", "B. 0 1 2", "C. 0 1 2 3", "D. 1 2 3"]), "answer": "1", "explanation": "当i等于3时break退出循环，所以只打印了0、1、2。print在break后面，i=3时不会被打印。", "hints": json.dumps(["i=3时会break", "break前的print才会执行", "3会不会被打印出来？"])},
    {"kp": "循环进阶", "difficulty": "intermediate", "question_type": "boss", "question": "以下代码输出多少个数字？\nfor i in range(5):\n    if i % 2 == 0:\n        continue\n    print(i)", "options": json.dumps(["A. 5个", "B. 3个", "C. 2个", "D. 0个"]), "answer": "2", "explanation": "i是偶数(0,2,4)时continue跳过，只有奇数1和3会被打印，共2个数字。", "hints": json.dumps(["%是取余", "偶数时continue跳过", "什么数除以2余1？"])},

    # ===== 函数入门（10题） =====
    {"kp": "函数入门", "difficulty": "beginner", "question_type": "practice", "question": "定义函数使用哪个关键字？", "options": json.dumps(["A. function", "B. def", "C. func", "D. define"]), "answer": "1", "explanation": "Python中用def关键字来定义函数，def是define（定义）的缩写。", "hints": json.dumps(["是define的缩写", "三个字母"])},
    {"kp": "函数入门", "difficulty": "beginner", "question_type": "practice", "question": "函数中return语句的作用是什么？", "options": json.dumps(["A. 打印输出", "B. 返回一个值并结束函数", "C. 暂停函数执行", "D. 重新开始函数"]), "answer": "1", "explanation": "return用于从函数中返回一个值，执行return后函数立即结束，后面的代码不会再执行。", "hints": json.dumps(["return是'返回'的意思", "函数执行到return就停止了"])},
    {"kp": "函数入门", "difficulty": "beginner", "question_type": "practice", "question": "def add(a, b): return a + b\n调用add(3, 5)的结果是？", "options": json.dumps(["A. 35", "B. 8", "C. None", "D. 报错"]), "answer": "1", "explanation": "add(3,5)将3传给a，5传给b，返回a+b=8。", "hints": json.dumps(["3+5=?", "a和b是参数名"])},
    {"kp": "函数入门", "difficulty": "beginner", "question_type": "practice", "question": "以下哪个函数定义是正确的？", "options": json.dumps(["A. def my_func[]:", "B. def my_func():", "C. function my_func():", "D. def my_func{}:"]), "answer": "1", "explanation": "Python函数定义语法：def关键字+函数名+圆括号+冒号。括号内可以放参数，没有参数也要写空括号。", "hints": json.dumps(["函数名后面是圆括号", "def关键字开头"])},
    {"kp": "函数入门", "difficulty": "beginner", "question_type": "practice", "question": "def greet(): print('Hello')\ngreet() 会输出什么？", "options": json.dumps(["A. 'Hello'", "B. Hello", "C. greet", "D. 什么都不输出"]), "answer": "1", "explanation": "greet()调用函数，会执行print('Hello')，输出Hello（不带引号）。", "hints": json.dumps(["print会输出内容", "不带引号"])},
    {"kp": "函数入门", "difficulty": "beginner", "question_type": "practice", "question": "def double(x):\n    return x * 2\nr = double(double(3))\nr的值是多少？", "options": json.dumps(["A. 6", "B. 12", "C. 9", "D. 3"]), "answer": "1", "explanation": "double(3)返回6，再double(6)返回12。函数可以嵌套调用。", "hints": json.dumps(["先算里面的double(3)", "再把结果传给外面的double"])},
    {"kp": "函数入门", "difficulty": "intermediate", "question_type": "practice", "question": "以下代码输出什么？\ndef func(x=[]):\n    x.append(1)\n    return x\nprint(func())\nprint(func())", "options": json.dumps(["A. [1] [1]", "B. [1] [1,1]", "C. 报错", "D. [] []"]), "answer": "1", "explanation": "Python的默认参数只在定义时求值一次，所以x=[]是同一个列表对象。第一次调用添加1变成[1]，第二次继续添加变成[1,1]。这是常见的'坑'。", "hints": json.dumps(["默认参数只创建一次", "列表是可变的"])},
    {"kp": "函数入门", "difficulty": "intermediate", "question_type": "practice", "question": "def calc(a, b, op='+'):\n    if op == '+': return a+b\n    elif op == '-': return a-b\n    else: return a*b\ncalc(5, 3, '-')的结果是？", "options": json.dumps(["A. 8", "B. 2", "C. 15", "D. 报错"]), "answer": "1", "explanation": "calc(5, 3, '-')将op设为'-'，走elif分支，返回5-3=2。op参数有默认值'+'，但如果传了就用传的值。", "hints": json.dumps(["op被指定为'-'", "5-3=?"])},
    {"kp": "函数入门", "difficulty": "intermediate", "question_type": "boss", "question": "以下代码输出什么？\ndef outer(x):\n    def inner(y):\n        return x + y\n    return inner\nf = outer(10)\nprint(f(5))", "options": json.dumps(["A. 15", "B. 5", "C. 10", "D. 报错"]), "answer": "0", "explanation": "outer(10)返回inner函数，且inner记住了x=10（闭包）。然后f(5)调用inner(5)，返回10+5=15。", "hints": json.dumps(["outer返回的是函数", "inner记住了x=10"])},
    {"kp": "函数入门", "difficulty": "intermediate", "question_type": "boss", "question": "以下代码输出什么？\ndef multiply(a, b=2, *args):\n    result = a * b\n    for n in args:\n        result *= n\n    return result\nprint(multiply(3, 4, 5, 6))", "options": json.dumps(["A. 360", "B. 24", "C. 12", "D. 报错"]), "answer": "0", "explanation": "multiply(3,4,5,6)：a=3, b=4, args=(5,6)。先3*4=12，再*5=60，再*6=360。", "hints": json.dumps(["a=3, b=4", "*args收集多余参数", "一步步乘：3×4×5×6"])},

    # ===== 字符串与切片（10题） =====
    {"kp": "字符串与切片", "difficulty": "beginner", "question_type": "practice", "question": "s = 'Python'，s[0]的值是？", "options": json.dumps(["A. 'y'", "B. 'P'", "C. 'n'", "D. 报错"]), "answer": "1", "explanation": "字符串索引从0开始，s[0]取第一个字符'P'。", "hints": json.dumps(["索引从0开始", "第一个字符是什么？"])},
    {"kp": "字符串与切片", "difficulty": "beginner", "question_type": "practice", "question": "s = 'Python'，s[-1]的值是？", "options": json.dumps(["A. 'P'", "B. 'y'", "C. 'n'", "D. 'o'"]), "answer": "2", "explanation": "负数索引从右往左数，-1表示最后一个字符，即'n'。", "hints": json.dumps(["-1是最后一个", "从右往左数"])},
    {"kp": "字符串与切片", "difficulty": "beginner", "question_type": "practice", "question": "s = 'Hello World'，s[0:5]的结果是？", "options": json.dumps(["A. 'Hello'", "B. 'Hello '", "C. 'World'", "D. 'Hell'"]), "answer": "0", "explanation": "切片[0:5]从索引0开始到索引5（不包含），取索引0-4的字符，即'Hello'。", "hints": json.dumps(["包含开头，不包含结尾", "索引0到4是哪些字符？"])},
    {"kp": "字符串与切片", "difficulty": "beginner", "question_type": "practice", "question": "s = 'Python'，s[::-1]的结果是？", "options": json.dumps(["A. 'Python'", "B. 'nohtyP'", "C. 'P'", "D. 报错"]), "answer": "1", "explanation": "步长为-1表示反向取字符，[::-1]是反转字符串的经典写法。", "hints": json.dumps(["步长-1是反向", "倒过来写"])},
    {"kp": "字符串与切片", "difficulty": "beginner", "question_type": "practice", "question": "'hello'.upper()的结果是？", "options": json.dumps(["A. 'HELLO'", "B. 'Hello'", "C. 'hello'", "D. 'HELLO!'"]), "answer": "0", "explanation": "upper()方法将字符串中所有小写字母转换为大写。", "hints": json.dumps(["upper是'大写'的意思", "全部变大写"])},
    {"kp": "字符串与切片", "difficulty": "beginner", "question_type": "practice", "question": "'a,b,c'.split(',')的结果是？", "options": json.dumps(["A. 'abc'", "B. ['a', 'b', 'c']", "C. ['a,b,c']", "D. 'a b c'"]), "answer": "1", "explanation": "split(',')以逗号为分隔符把字符串拆成一个列表，返回['a', 'b', 'c']。", "hints": json.dumps(["split是'分割'的意思", "用逗号切开"])},
    {"kp": "字符串与切片", "difficulty": "intermediate", "question_type": "practice", "question": "以下哪个f-string的写法是正确的？", "options": json.dumps(["A. f'我叫{name}'", "B. f'我叫[name]'", "C. f'我叫(name)'", "D. f'我叫$name'"]), "answer": "0", "explanation": "f-string在字符串前加f，花括号{}内放变量名或表达式。", "hints": json.dumps(["f开头", "花括号{}包变量"])},
    {"kp": "字符串与切片", "difficulty": "intermediate", "question_type": "practice", "question": "'  hello  '.strip()的结果是？", "options": json.dumps(["A. 'hello'", "B. '  hello'", "C. 'hello  '", "D. '  hello  '"]), "answer": "0", "explanation": "strip()去除字符串两端的空白字符（空格、换行、制表符等），不改变中间的字符。", "hints": json.dumps(["strip是'剥离'的意思", "去掉两端的空格"])},
    {"kp": "字符串与切片", "difficulty": "intermediate", "question_type": "boss", "question": "s = '0123456789'，s[2:8:2]的结果是？", "options": json.dumps(["A. '2468'", "B. '246'", "C. '234567'", "D. '1357'"]), "answer": "1", "explanation": "s[2:8:2]从索引2开始到索引8(不包含)，步长为2。取索引2、4、6，即'2'、'4'、'6'。", "hints": json.dumps(["从索引2开始", "每次跳2步", "到索引8之前停止"])},
    {"kp": "字符串与切片", "difficulty": "intermediate", "question_type": "boss", "question": "以下代码输出什么？\ns = 'a1b2c3'\nresult = ''.join([c.upper() for c in s if not c.isdigit()])\nprint(result)", "options": json.dumps(["A. 'ABC'", "B. 'a1b2c3'", "C. 'A1B2C3'", "D. 'abc'"]), "answer": "0", "explanation": "列表推导式遍历s中每个字符，筛选出非数字的字符（a,b,c），转大写后用join连接成'ABC'。", "hints": json.dumps(["筛选非数字字符", "转大写", "join连接"])},

    # ===== 列表与字典（10题） =====
    {"kp": "列表与字典", "difficulty": "beginner", "question_type": "practice", "question": "以下哪个是创建列表的正确方式？", "options": json.dumps(["A. (1, 2, 3)", "B. {1, 2, 3}", "C. [1, 2, 3]", "D. <1, 2, 3>"]), "answer": "2", "explanation": "列表用方括号[]创建，元组用圆括号()，集合用花括号{}。", "hints": json.dumps(["方括号", "想想[1,2,3]"])},
    {"kp": "列表与字典", "difficulty": "beginner", "question_type": "practice", "question": "nums = [1, 2, 3]; nums.append(4)后，nums的值是？", "options": json.dumps(["A. [1, 2, 3]", "B. [4, 1, 2, 3]", "C. [1, 2, 3, 4]", "D. [1, 2, 3, [4]]"]), "answer": "2", "explanation": "append()方法把元素添加到列表末尾，nums变为[1, 2, 3, 4]。", "hints": json.dumps(["append是'追加'的意思", "加到末尾"])},
    {"kp": "列表与字典", "difficulty": "beginner", "question_type": "practice", "question": "以下哪个是创建字典的正确方式？", "options": json.dumps(["A. ['name': '小明']", "B. {'name': '小明'}", "C. ('name': '小明')", "D. <'name': '小明'>"]), "answer": "1", "explanation": "字典用花括号{}创建，包含键值对，键和值之间用冒号分隔。", "hints": json.dumps(["花括号", "键值对用冒号连接"])},
    {"kp": "列表与字典", "difficulty": "beginner", "question_type": "practice", "question": "d = {'name': '小明', 'age': 18}\nd['name']的值是？", "options": json.dumps(["A. 小明", "B. 18", "C. name", "D. 报错"]), "answer": "0", "explanation": "通过键名来访问字典中的值，d['name']返回键'name'对应的值'小明'。", "hints": json.dumps(["用键名访问", "'name'对应的值是什么？"])},
    {"kp": "列表与字典", "difficulty": "beginner", "question_type": "practice", "question": "len([1, 2, 3, 4, 5])的结果是？", "options": json.dumps(["A. 4", "B. 5", "C. 6", "D. 报错"]), "answer": "1", "explanation": "len()函数返回列表的元素个数，5个元素返回5。", "hints": json.dumps(["数一数有几个元素", "len是length的缩写"])},
    {"kp": "列表与字典", "difficulty": "beginner", "question_type": "practice", "question": "nums = [3, 1, 2]; nums.sort()后，nums的值是？", "options": json.dumps(["A. [3, 1, 2]", "B. [1, 2, 3]", "C. [3, 2, 1]", "D. None"]), "answer": "1", "explanation": "sort()方法对列表进行原地排序，默认从小到大排列。注意sort()返回None，但列表本身被修改了。", "hints": json.dumps(["sort是'排序'的意思", "从小到大"])},
    {"kp": "列表与字典", "difficulty": "intermediate", "question_type": "practice", "question": "[x**2 for x in range(1, 5)]的结果是？", "options": json.dumps(["A. [1, 4, 9, 16]", "B. [2, 4, 6, 8]", "C. [1, 4, 9, 16, 25]", "D. [0, 1, 4, 9]"]), "answer": "0", "explanation": "列表推导式，x从1到4（range(1,5)不含5），计算x²，得到[1, 4, 9, 16]。", "hints": json.dumps(["range(1,5)是1到4", "每个数平方"])},
    {"kp": "列表与字典", "difficulty": "intermediate", "question_type": "practice", "question": "d = {'a':1, 'b':2}; d.get('c', 0)的结果是？", "options": json.dumps(["A. None", "B. 0", "C. 报错", "D. 'c'"]), "answer": "1", "explanation": "get()方法在键不存在时返回默认值（第二个参数），这里'c'不存在所以返回0。用[]访问不存在的键会报错，get()更安全。", "hints": json.dumps(["get的第二个参数是默认值", "键'c'不存在"])},
    {"kp": "列表与字典", "difficulty": "intermediate", "question_type": "boss", "question": "以下代码输出什么？\nitems = [1, 2, 3, 2, 1, 4, 2]\nresult = {x: items.count(x) for x in set(items)}\nprint(result.get(2))", "options": json.dumps(["A. 1", "B. 2", "C. 3", "D. 4"]), "answer": "2", "explanation": "set(items)去重得到{1,2,3,4}，字典推导式统计每个元素出现次数，2出现3次，result.get(2)返回3。", "hints": json.dumps(["set去重", "count统计出现次数", "2出现了几次？"])},
    {"kp": "列表与字典", "difficulty": "intermediate", "question_type": "boss", "question": "以下代码输出什么？\nmatrix = [[1,2],[3,4]]\nflat = [x for row in matrix for x in row]\nprint(flat)", "options": json.dumps(["A. [[1,2],[3,4]]", "B. [1, 2, 3, 4]", "C. [(1,3),(2,4)]", "D. 报错"]), "answer": "1", "explanation": "嵌套列表推导式，先遍历matrix的每一行，再遍历每行中的每个元素，展平成[1,2,3,4]。", "hints": json.dumps(["先遍历每一行", "再遍历行内每个元素", "结果是一维列表"])},

    # ===== 文件IO（10题） =====
    {"kp": "文件IO", "difficulty": "beginner", "question_type": "practice", "question": "打开文件使用哪个函数？", "options": json.dumps(["A. file()", "B. read()", "C. open()", "D. fopen()"]), "answer": "2", "explanation": "Python中使用open()函数打开文件，返回一个文件对象。", "hints": json.dumps(["是open不是file", "open就是'打开'"])},
    {"kp": "文件IO", "difficulty": "beginner", "question_type": "practice", "question": "以只读模式打开文件，mode参数应该写什么？", "options": json.dumps(["A. 'w'", "B. 'r'", "C. 'a'", "D. 'x'"]), "answer": "1", "explanation": "'r'代表read（只读），'w'是write（写入），'a'是append（追加）。", "hints": json.dumps(["r是read的首字母", "只读=read"])},
    {"kp": "文件IO", "difficulty": "beginner", "question_type": "practice", "question": "with open('f.txt', 'w') as f:\n    f.write('hello')\n这段代码执行后，文件会自动关闭吗？", "options": json.dumps(["A. 会自动关闭", "B. 不会，需要手动f.close()", "C. 取决于文件大小", "D. 会报错"]), "answer": "0", "explanation": "with语句会在代码块结束后自动调用f.close()关闭文件，即使发生异常也能保证关闭。这是推荐的文件操作方式。", "hints": json.dumps(["with语句的用途", "自动管理资源"])},
    {"kp": "文件IO", "difficulty": "beginner", "question_type": "practice", "question": "以追加模式打开文件，mode参数应该写什么？", "options": json.dumps(["A. 'r'", "B. 'w'", "C. 'a'", "D. 'r+'"]), "answer": "2", "explanation": "'a'代表append（追加），写入的内容添加到文件末尾，不会覆盖原有内容。'w'会覆盖。", "hints": json.dumps(["a是append的首字母", "追加=加到末尾"])},
    {"kp": "文件IO", "difficulty": "beginner", "question_type": "practice", "question": "读取文件全部内容使用哪个方法？", "options": json.dumps(["A. f.readline()", "B. f.readlines()", "C. f.read()", "D. f.write()"]), "answer": "2", "explanation": "read()读取文件全部内容并返回字符串。readline()只读一行，readlines()读所有行返回列表。", "hints": json.dumps(["read是'读取'", "不带参数读全部"])},
    {"kp": "文件IO", "difficulty": "beginner", "question_type": "practice", "question": "f.readlines()返回什么类型？", "options": json.dumps(["A. 字符串", "B. 列表", "C. 字典", "D. 整数"]), "answer": "1", "explanation": "readlines()读取所有行，返回一个列表，每个元素是文件中的一行字符串（包含换行符）。", "hints": json.dumps(["lines是复数", "多行返回什么容器？"])},
    {"kp": "文件IO", "difficulty": "intermediate", "question_type": "practice", "question": "用'w'模式打开一个已存在的文件，会发生什么？", "options": json.dumps(["A. 在末尾追加内容", "B. 清空文件原有内容", "C. 报错", "D. 读取文件内容"]), "answer": "1", "explanation": "'w'模式会清空（覆盖）文件原有内容，如果文件不存在则创建新文件。要保留原有内容请用'a'模式。", "hints": json.dumps(["w是write", "写入会覆盖"])},
    {"kp": "文件IO", "difficulty": "intermediate", "question_type": "practice", "question": "处理中文文件时，应该指定什么编码？", "options": json.dumps(["A. encoding='ascii'", "B. encoding='gbk'", "C. encoding='utf-8'", "D. 不需要指定"]), "answer": "2", "explanation": "utf-8是最通用的编码，支持中文和几乎所有语言的字符。处理中文文件时建议显式指定encoding='utf-8'。", "hints": json.dumps(["支持中文的编码", "utf-8是通用编码"])},
    {"kp": "文件IO", "difficulty": "intermediate", "question_type": "boss", "question": "以下代码输出什么？\nwith open('test.txt', 'w') as f:\n    f.write('第一行\\n')\n    f.write('第二行\\n')\nwith open('test.txt', 'r') as f:\n    lines = f.readlines()\n    print(len(lines))", "options": json.dumps(["A. 0", "B. 1", "C. 2", "D. 3"]), "answer": "2", "explanation": "写入了2行（每行带\\n），readlines()读出来也是2个元素，所以len(lines)=2。", "hints": json.dumps(["写了几行？", "readlines每行一个元素"])},
    {"kp": "文件IO", "difficulty": "intermediate", "question_type": "boss", "question": "以下代码中，如果文件不存在会怎样？\nwith open('data.txt', 'r') as f:\n    content = f.read()", "options": json.dumps(["A. 创建空文件", "B. 返回空字符串", "C. 抛出FileNotFoundError", "D. 返回None"]), "answer": "2", "explanation": "'r'模式要求文件必须存在，如果不存在会抛出FileNotFoundError异常。'w'和'a'模式在文件不存在时会自动创建。", "hints": json.dumps(["r模式不创建文件", "文件不存在会报什么错？"])},

    # ===== 异常处理（10题） =====
    {"kp": "异常处理", "difficulty": "beginner", "question_type": "practice", "question": "try-except语句的作用是什么？", "options": json.dumps(["A. 让程序运行更快", "B. 捕获并处理异常，防止程序崩溃", "C. 定义函数", "D. 循环执行代码"]), "answer": "1", "explanation": "try-except用于捕获运行时可能出现的异常，并在except块中处理，让程序不会因为一个错误就崩溃退出。", "hints": json.dumps(["try是'尝试'", "except是'除了'发生错误时"])},
    {"kp": "异常处理", "difficulty": "beginner", "question_type": "practice", "question": "int('abc')会抛出什么异常？", "options": json.dumps(["A. TypeError", "B. ValueError", "C. ZeroDivisionError", "D. KeyError"]), "answer": "1", "explanation": "int()无法将'abc'转换为整数，因为'abc'不是有效的数字字符串，会抛出ValueError（值错误）。", "hints": json.dumps(["不能转成数字", "值是无效的"])},
    {"kp": "异常处理", "difficulty": "beginner", "question_type": "practice", "question": "1 / 0 会抛出什么异常？", "options": json.dumps(["A. ValueError", "B. TypeError", "C. ZeroDivisionError", "D. OverflowError"]), "answer": "2", "explanation": "除以0在数学上没有定义，Python会抛出ZeroDivisionError（除零错误）。", "hints": json.dumps(["分母不能是0", "zero+division+error"])},
    {"kp": "异常处理", "difficulty": "beginner", "question_type": "practice", "question": "finally块中的代码什么时候执行？", "options": json.dumps(["A. 只有不发生异常时", "B. 只有发生异常时", "C. 无论是否发生异常都会执行", "D. 永远不会执行"]), "answer": "2", "explanation": "finally块始终会执行，无论try块中是否发生异常，常用于释放资源（如关闭文件）。", "hints": json.dumps(["finally是'最终'的意思", "不管怎样都会执行"])},
    {"kp": "异常处理", "difficulty": "beginner", "question_type": "practice", "question": "以下哪种写法可以捕获多种异常？", "options": json.dumps(["A. except (ValueError, TypeError):", "B. except ValueError, TypeError:", "C. except [ValueError, TypeError]:", "D. except ValueError + TypeError:"]), "answer": "0", "explanation": "用元组(ValueError, TypeError)可以同时捕获多种异常类型。", "hints": json.dumps(["用括号括起来", "元组形式"])},
    {"kp": "异常处理", "difficulty": "beginner", "question_type": "practice", "question": "d = {'a': 1}; d['b'] 会抛出什么异常？", "options": json.dumps(["A. ValueError", "B. IndexError", "C. KeyError", "D. AttributeError"]), "answer": "2", "explanation": "访问字典中不存在的键'b'会抛出KeyError。使用d.get('b')可以避免异常，返回None。", "hints": json.dumps(["键不存在", "key就是键"])},
    {"kp": "异常处理", "difficulty": "intermediate", "question_type": "practice", "question": "except后面不写异常类型（裸except）有什么问题？", "options": json.dumps(["A. 语法错误", "B. 会捕获所有异常，包括系统退出等，可能隐藏bug", "C. 运行更慢", "D. 没有任何问题"]), "answer": "1", "explanation": "裸except会捕获所有异常，包括KeyboardInterrupt和SystemExit，可能让程序难以调试。应该总是指定要捕获的异常类型。", "hints": json.dumps(["太宽泛了", "可能隐藏真正的bug"])},
    {"kp": "异常处理", "difficulty": "intermediate", "question_type": "practice", "question": "else块在try-except中什么时候执行？", "options": json.dumps(["A. 发生异常时", "B. 不发生异常时", "C. 总是执行", "D. 从不执行"]), "answer": "1", "explanation": "else块只在try块没有发生任何异常时执行。如果发生异常被except捕获，else不会执行。", "hints": json.dumps(["else=否则", "没有异常才执行"])},
    {"kp": "异常处理", "difficulty": "intermediate", "question_type": "boss", "question": "以下代码输出什么？\ndef test():\n    try:\n        return 1\n    finally:\n        return 2\nprint(test())", "options": json.dumps(["A. 1", "B. 2", "C. None", "D. 报错"]), "answer": "1", "explanation": "finally中的return会覆盖try中的return。即使try先return 1，finally块在函数返回前执行，其return 2覆盖了之前的返回值。", "hints": json.dumps(["finally总是执行", "finally的return会覆盖"])},
    {"kp": "异常处理", "difficulty": "intermediate", "question_type": "boss", "question": "以下代码输出什么？\ntry:\n    raise ValueError('出错了')\nexcept ValueError as e:\n    print(type(e).__name__)\nfinally:\n    print('结束')", "options": json.dumps(["A. ValueError\\n结束", "B. 出错了\\n结束", "C. ValueError", "D. 报错"]), "answer": "0", "explanation": "raise抛出ValueError，except捕获后打印异常类型名'ValueError'，finally打印'结束'。", "hints": json.dumps(["raise是抛出异常", "except捕获并处理", "finally始终执行"])},

    # ===== 模块与包（10题） =====
    {"kp": "模块与包", "difficulty": "beginner", "question_type": "practice", "question": "导入整个模块使用什么关键字？", "options": json.dumps(["A. include", "B. require", "C. import", "D. using"]), "answer": "2", "explanation": "Python使用import关键字导入模块，如import math。", "hints": json.dumps(["import是'导入'的意思", "三个字母的常用关键字"])},
    {"kp": "模块与包", "difficulty": "beginner", "question_type": "practice", "question": "import math后，如何调用sqrt函数？", "options": json.dumps(["A. sqrt(16)", "B. math.sqrt(16)", "C. math->sqrt(16)", "D. import sqrt(16)"]), "answer": "1", "explanation": "导入整个模块后，需要用模块名.函数名()的方式调用，即math.sqrt(16)。", "hints": json.dumps(["模块名.函数名", "点号连接"])},
    {"kp": "模块与包", "difficulty": "beginner", "question_type": "practice", "question": "from math import sqrt 导入后，如何调用sqrt？", "options": json.dumps(["A. math.sqrt(16)", "B. sqrt(16)", "C. math::sqrt(16)", "D. import.sqrt(16)"]), "answer": "1", "explanation": "from...import...直接导入函数，调用时不需要加模块名前缀，直接sqrt(16)即可。", "hints": json.dumps(["直接导入了函数名", "不需要模块前缀"])},
    {"kp": "模块与包", "difficulty": "beginner", "question_type": "practice", "question": "import numpy as np 中as的作用是什么？", "options": json.dumps(["A. 导入numpy的所有内容", "B. 给numpy起别名np", "C. 只导入np函数", "D. 导入失败时用np替代"]), "answer": "1", "explanation": "as关键字用于给模块起别名，之后可以用np代替numpy，如np.array()。", "hints": json.dumps(["as是'作为'的意思", "起个短名字"])},
    {"kp": "模块与包", "difficulty": "beginner", "question_type": "practice", "question": "Python中安装第三方包使用什么工具？", "options": json.dumps(["A. npm", "B. apt", "C. pip", "D. gem"]), "answer": "2", "explanation": "pip是Python的包管理工具，用于安装、卸载和管理第三方库。npm是Node.js的，apt是Linux的。", "hints": json.dumps(["Python的包管理器", "三个字母，p开头"])},
    {"kp": "模块与包", "difficulty": "beginner", "question_type": "practice", "question": "random.randint(1, 10)返回什么？", "options": json.dumps(["A. 1到10之间的随机整数（含1和10）", "B. 1到10之间的随机整数（不含10）", "C. 0到9之间的随机整数", "D. 随机浮点数"]), "answer": "0", "explanation": "randint(a, b)返回a到b之间的随机整数，包含a和b两端。", "hints": json.dumps(["randint=int随机整数", "包含两端"])},
    {"kp": "模块与包", "difficulty": "intermediate", "question_type": "practice", "question": "__init__.py文件的作用是什么？", "options": json.dumps(["A. 标记一个目录为Python包", "B. 初始化变量", "C. 定义程序入口", "D. 没有实际作用"]), "answer": "0", "explanation": "__init__.py文件用于标识一个目录为Python包，可以是空文件，也可以包含包的初始化代码。", "hints": json.dumps(["init是初始化的意思", "标识目录为包"])},
    {"kp": "模块与包", "difficulty": "intermediate", "question_type": "practice", "question": "datetime.datetime.now()返回什么？", "options": json.dumps(["A. 当前日期", "B. 当前时间戳", "C. 当前日期和时间", "D. 今天的日期字符串"]), "answer": "2", "explanation": "datetime.datetime.now()返回当前的日期和时间，是一个datetime对象，包含年月日时分秒微秒。", "hints": json.dumps(["now='现在'", "日期+时间"])},
    {"kp": "模块与包", "difficulty": "intermediate", "question_type": "boss", "question": "以下哪种导入方式是正确的？", "options": json.dumps(["A. from math import *", "B. import * from math", "C. from * import math", "D. import math.*"]), "answer": "0", "explanation": "from math import * 会导入math模块中的所有公有名称，但这种方式不推荐，会污染命名空间。", "hints": json.dumps(["from 模块 import 内容", "星号表示所有"])},
    {"kp": "模块与包", "difficulty": "intermediate", "question_type": "boss", "question": "import json后，json.dumps({'a':1})返回什么？", "options": json.dumps(["A. {'a': 1}", "B. '{\"a\": 1}'", "C. {a:1}", "D. 报错"]), "answer": "1", "explanation": "json.dumps()将Python字典转换为JSON字符串。注意JSON中的键和字符串值必须用双引号。", "hints": json.dumps(["dumps=转字符串", "JSON用双引号"])},

    # ===== 面向对象基础（10题） =====
    {"kp": "面向对象基础", "difficulty": "beginner", "question_type": "practice", "question": "定义类使用哪个关键字？", "options": json.dumps(["A. object", "B. class", "C. type", "D. struct"]), "answer": "1", "explanation": "Python中使用class关键字定义类，如class Dog:。", "hints": json.dumps(["class是'类'的意思", "5个字母"])},
    {"kp": "面向对象基础", "difficulty": "beginner", "question_type": "practice", "question": "类中方法的第一个参数通常是什么？", "options": json.dumps(["A. this", "B. that", "C. self", "D. it"]), "answer": "2", "explanation": "Python类中实例方法的第一个参数必须是self（约定俗成），代表实例本身。调用时不需要手动传self。", "hints": json.dumps(["代表实例本身", "4个字母，s开头"])},
    {"kp": "面向对象基础", "difficulty": "beginner", "question_type": "practice", "question": "__init__方法的作用是什么？", "options": json.dumps(["A. 销毁对象", "B. 初始化对象属性", "C. 复制对象", "D. 打印对象信息"]), "answer": "1", "explanation": "__init__是构造方法，在创建对象时自动调用，用于初始化对象的属性（如self.name = name）。", "hints": json.dumps(["init=初始化", "创建对象时自动调用"])},
    {"kp": "面向对象基础", "difficulty": "beginner", "question_type": "practice", "question": "class Dog:\n    def __init__(self, name):\n        self.name = name\n如何创建Dog对象？", "options": json.dumps(["A. Dog('旺财')", "B. new Dog('旺财')", "C. Dog.new('旺财')", "D. create Dog('旺财')"]), "answer": "0", "explanation": "在Python中，直接用类名加括号的方式创建对象：Dog('旺财')。不需要new关键字。", "hints": json.dumps(["直接用类名+括号", "不需要new关键字"])},
    {"kp": "面向对象基础", "difficulty": "beginner", "question_type": "practice", "question": "子类继承父类使用什么语法？", "options": json.dumps(["A. class 子类 extends 父类:", "B. class 子类(父类):", "C. class 子类 inherits 父类:", "D. class 子类 : 父类"]), "answer": "1", "explanation": "Python继承语法：class 子类名(父类名):，在括号中指定父类。", "hints": json.dumps(["把父类放在括号里", "不是extends"])},
    {"kp": "面向对象基础", "difficulty": "beginner", "question_type": "practice", "question": "在子类中调用父类方法使用什么？", "options": json.dumps(["A. parent.method()", "B. super().method()", "C. base.method()", "D. this.method()"]), "answer": "1", "explanation": "super()返回父类的引用，super().method()调用父类的方法。常用于子类的__init__中调用父类的__init__。", "hints": json.dumps(["super是'超级'即父类", "5个字母的方法"])},
    {"kp": "面向对象基础", "difficulty": "intermediate", "question_type": "practice", "question": "类属性与实例属性的区别？", "options": json.dumps(["A. 没有区别", "B. 类属性所有实例共享，实例属性各自独立", "C. 类属性只能读不能写", "D. 实例属性比类属性优先级低"]), "answer": "1", "explanation": "类属性定义在类体中、方法外，所有实例共享同一份数据。实例属性定义在__init__中用self.xxx赋值，每个实例各自独立。", "hints": json.dumps(["类属性=共享", "实例属性=独立"])},
    {"kp": "面向对象基础", "difficulty": "intermediate", "question_type": "practice", "question": "以下代码输出什么？\nclass A:\n    x = 1\na = A()\nA.x = 2\nprint(a.x)", "options": json.dumps(["A. 1", "B. 2", "C. None", "D. 报错"]), "answer": "1", "explanation": "x是类属性，通过A.x修改后，所有实例看到的x都变成了2。", "hints": json.dumps(["x是类属性", "改了类属性会影响所有实例"])},
    {"kp": "面向对象基础", "difficulty": "intermediate", "question_type": "boss", "question": "以下代码输出什么？\nclass Parent:\n    def greet(self):\n        return 'Hello'\nclass Child(Parent):\n    def greet(self):\n        return super().greet() + ' World'\nc = Child()\nprint(c.greet())", "options": json.dumps(["A. 'Hello'", "B. 'Hello World'", "C. 'World'", "D. 报错"]), "answer": "1", "explanation": "Child重写了greet方法，但通过super().greet()调用了父类的greet()得到'Hello'，再加上' World'，最终输出'Hello World'。", "hints": json.dumps(["super()调用父类方法", "字符串拼接"])},
    {"kp": "面向对象基础", "difficulty": "intermediate", "question_type": "boss", "question": "以下代码输出什么？\nclass Counter:\n    count = 0\n    def __init__(self):\n        Counter.count += 1\nc1 = Counter()\nc2 = Counter()\nprint(Counter.count)", "options": json.dumps(["A. 0", "B. 1", "C. 2", "D. 报错"]), "answer": "2", "explanation": "count是类属性，每次创建实例时__init__中Counter.count+=1，创建两个实例后count=2。这是统计实例数量的经典模式。", "hints": json.dumps(["类属性所有实例共享", "创建了几个实例？"])},
]


VIDEOS_DATA = [
    {"kp": "Python入门", "video_type": "explanation", "difficulty": "beginner", "title": "【Python教程】600集Python从入门到精通教程（2024最新版）", "url": "https://www.bilibili.com/video/BV1qW4y1a7fU", "duration": "很长", "author": "黑马程序员"},
    {"kp": "Python入门", "video_type": "explanation", "difficulty": "beginner", "title": "Python零基础入门教程（全72集）", "url": "https://www.bilibili.com/video/BV1wD4y1o7AS", "duration": "20小时", "author": "尚硅谷"},
    {"kp": "Python入门", "video_type": "practice", "difficulty": "beginner", "title": "Python入门到实战，超详细的小白入门教程", "url": "https://www.bilibili.com/video/BV1cV4y1P7R8", "duration": "6小时", "author": "IT私塾"},

    {"kp": "变量", "video_type": "explanation", "difficulty": "beginner", "title": "Python变量与数据类型详解", "url": "https://www.bilibili.com/video/BV1qW4y1a7fU?p=5", "duration": "30分钟", "author": "黑马程序员"},
    {"kp": "变量", "video_type": "explanation", "difficulty": "beginner", "title": "Python教程 - 变量是什么？怎么用？", "url": "https://www.bilibili.com/video/BV1wD4y1o7AS?p=6", "duration": "25分钟", "author": "尚硅谷"},

    {"kp": "数据类型", "video_type": "explanation", "difficulty": "beginner", "title": "Python六种基本数据类型详解", "url": "https://www.bilibili.com/video/BV1qW4y1a7fU?p=8", "duration": "45分钟", "author": "黑马程序员"},
    {"kp": "数据类型", "video_type": "explanation", "difficulty": "beginner", "title": "数据类型-数字、字符串、布尔值", "url": "https://www.bilibili.com/video/BV1wD4y1o7AS?p=10", "duration": "40分钟", "author": "尚硅谷"},

    {"kp": "条件语句", "video_type": "explanation", "difficulty": "beginner", "title": "Python if判断语句教程", "url": "https://www.bilibili.com/video/BV1qW4y1a7fU?p=12", "duration": "35分钟", "author": "黑马程序员"},
    {"kp": "条件语句", "video_type": "explanation", "difficulty": "beginner", "title": "if-else条件判断详解", "url": "https://www.bilibili.com/video/BV1wD4y1o7AS?p=15", "duration": "30分钟", "author": "尚硅谷"},

    {"kp": "循环基础", "video_type": "explanation", "difficulty": "beginner", "title": "Python for循环和while循环", "url": "https://www.bilibili.com/video/BV1qW4y1a7fU?p=15", "duration": "50分钟", "author": "黑马程序员"},
    {"kp": "循环基础", "video_type": "explanation", "difficulty": "beginner", "title": "循环语句基础-range与for", "url": "https://www.bilibili.com/video/BV1wD4y1o7AS?p=18", "duration": "45分钟", "author": "尚硅谷"},

    {"kp": "循环进阶", "video_type": "explanation", "difficulty": "intermediate", "title": "break和continue的区别", "url": "https://www.bilibili.com/video/BV1qW4y1a7fU?p=17", "duration": "30分钟", "author": "黑马程序员"},
    {"kp": "循环进阶", "video_type": "explanation", "difficulty": "intermediate", "title": "循环嵌套与九九乘法表", "url": "https://www.bilibili.com/video/BV1wD4y1o7AS?p=22", "duration": "40分钟", "author": "尚硅谷"},

    {"kp": "函数入门", "video_type": "explanation", "difficulty": "beginner", "title": "Python函数入门教程", "url": "https://www.bilibili.com/video/BV1qW4y1a7fU?p=20", "duration": "50分钟", "author": "黑马程序员"},
    {"kp": "函数入门", "video_type": "explanation", "difficulty": "beginner", "title": "函数定义、参数和返回值", "url": "https://www.bilibili.com/video/BV1wD4y1o7AS?p=25", "duration": "45分钟", "author": "尚硅谷"},
    {"kp": "函数入门", "video_type": "practice", "difficulty": "beginner", "title": "函数小练习：计算器函数", "url": "https://www.bilibili.com/video/BV1cV4y1P7R8?p=12", "duration": "20分钟", "author": "IT私塾"},

    {"kp": "字符串与切片", "video_type": "讲解", "difficulty": "基础", "title": "【语法基础】字符串编码与字符串常见操作", "url": "https://www.bilibili.com/video/BV1rpWjevEip", "duration": "45:00", "author": "Python官方课程"},
    {"kp": "字符串与切片", "video_type": "讲解", "difficulty": "基础", "title": "【语法基础】字符串的查找、判断、修改", "url": "https://www.bilibili.com/video/BV1rpWjevEip", "duration": "33:00", "author": "Python官方课程"},
    {"kp": "字符串与切片", "video_type": "讲解", "difficulty": "基础", "title": "字符串str-基本操作", "url": "https://www.bilibili.com/video/BV1sHU9BmEne", "duration": "15:00", "author": "黑马程序员"},
    {"kp": "字符串与切片", "video_type": "实战", "difficulty": "基础", "title": "字符串str-案例", "url": "https://www.bilibili.com/video/BV1sHU9BmEne", "duration": "10:00", "author": "黑马程序员"},

    {"kp": "列表与字典", "video_type": "讲解", "difficulty": "基础", "title": "【语法基础】列表的定义与增删改查，列表的推导式与嵌套", "url": "https://www.bilibili.com/video/BV1rpWjevEip", "duration": "40:00", "author": "Python官方课程"},
    {"kp": "列表与字典", "video_type": "讲解", "difficulty": "基础", "title": "【语法基础】元组、字典的定义与字典的增删改查", "url": "https://www.bilibili.com/video/BV1rpWjevEip", "duration": "40:00", "author": "Python官方课程"},
    {"kp": "列表与字典", "video_type": "讲解", "difficulty": "基础", "title": "【语法基础】字典的常见操作二、集合的格式及使用", "url": "https://www.bilibili.com/video/BV1rpWjevEip", "duration": "40:00", "author": "Python官方课程"},
    {"kp": "列表与字典", "video_type": "实战", "difficulty": "基础", "title": "列表list-案例1", "url": "https://www.bilibili.com/video/BV1sHU9BmEne", "duration": "12:00", "author": "黑马程序员"},
    {"kp": "列表与字典", "video_type": "实战", "difficulty": "基础", "title": "字典dict-案例实现", "url": "https://www.bilibili.com/video/BV1sHU9BmEne", "duration": "30:00", "author": "黑马程序员"},

    {"kp": "文件IO", "video_type": "讲解", "difficulty": "基础", "title": "Python文件读写(File I/O)", "url": "https://www.bilibili.com/video/BV19o4y1Q75E", "duration": "11:00", "author": "编程杨老师"},
    {"kp": "文件IO", "video_type": "讲解", "difficulty": "基础", "title": "【Python基础】第九章 文件处理（上）- open和with", "url": "https://www.bilibili.com/video/BV1NjQqYEEaM", "duration": "35:00", "author": "平哥教你写bug"},
    {"kp": "文件IO", "video_type": "讲解", "difficulty": "基础", "title": "【Python基础】第九章 文件处理（下）- csv文件处理", "url": "https://www.bilibili.com/video/BV1snQzYWEqa", "duration": "18:00", "author": "平哥教你写bug"},

    {"kp": "异常处理", "video_type": "讲解", "difficulty": "基础", "title": "【语法基础】异常模块与包（一）", "url": "https://www.bilibili.com/video/BV1rpWjevEip", "duration": "37:00", "author": "Python官方课程"},
    {"kp": "异常处理", "video_type": "讲解", "difficulty": "基础", "title": "【语法基础】异常模块与包（二）", "url": "https://www.bilibili.com/video/BV1rpWjevEip", "duration": "32:00", "author": "Python官方课程"},
    {"kp": "异常处理", "video_type": "讲解", "difficulty": "基础", "title": "异常-介绍", "url": "https://www.bilibili.com/video/BV1sHU9BmEne", "duration": "32:00", "author": "黑马程序员"},
    {"kp": "异常处理", "video_type": "实战", "difficulty": "基础", "title": "异常-案例代码完善", "url": "https://www.bilibili.com/video/BV1sHU9BmEne", "duration": "14:00", "author": "黑马程序员"},

    {"kp": "模块与包", "video_type": "讲解", "difficulty": "基础", "title": "模块-介绍", "url": "https://www.bilibili.com/video/BV1sHU9BmEne", "duration": "08:00", "author": "黑马程序员"},
    {"kp": "模块与包", "video_type": "讲解", "difficulty": "基础", "title": "模块-导入模块", "url": "https://www.bilibili.com/video/BV1sHU9BmEne", "duration": "17:00", "author": "黑马程序员"},
    {"kp": "模块与包", "video_type": "讲解", "difficulty": "基础", "title": "模块-自定义模块", "url": "https://www.bilibili.com/video/BV1sHU9BmEne", "duration": "26:00", "author": "黑马程序员"},
    {"kp": "模块与包", "video_type": "讲解", "difficulty": "基础", "title": "模块-包(package)", "url": "https://www.bilibili.com/video/BV1sHU9BmEne", "duration": "25:00", "author": "黑马程序员"},

    {"kp": "面向对象基础", "video_type": "讲解", "difficulty": "基础", "title": "面向对象基础-概述", "url": "https://www.bilibili.com/video/BV1sHU9BmEne", "duration": "11:00", "author": "黑马程序员"},
    {"kp": "面向对象基础", "video_type": "讲解", "difficulty": "基础", "title": "面向对象基础-类与对象", "url": "https://www.bilibili.com/video/BV1sHU9BmEne", "duration": "29:00", "author": "黑马程序员"},
    {"kp": "面向对象基础", "video_type": "讲解", "difficulty": "基础", "title": "面向对象基础-实例方法", "url": "https://www.bilibili.com/video/BV1sHU9BmEne", "duration": "13:00", "author": "黑马程序员"},
    {"kp": "面向对象基础", "video_type": "实战", "difficulty": "基础", "title": "面向对象基础-案例(教务系统-准备)", "url": "https://www.bilibili.com/video/BV1sHU9BmEne", "duration": "17:00", "author": "黑马程序员"},
    {"kp": "面向对象基础", "video_type": "实战", "difficulty": "基础", "title": "面向对象基础-案例(教务系统-添加学生信息)", "url": "https://www.bilibili.com/video/BV1sHU9BmEne", "duration": "14:00", "author": "黑马程序员"},
    {"kp": "面向对象基础", "video_type": "实战", "difficulty": "基础", "title": "面向对象基础-案例(教务系统-修改删除查询)", "url": "https://www.bilibili.com/video/BV1sHU9BmEne", "duration": "11:00", "author": "黑马程序员"},
    {"kp": "面向对象基础", "video_type": "实战", "difficulty": "基础", "title": "面向对象基础-案例(教务系统-运行测试)", "url": "https://www.bilibili.com/video/BV1sHU9BmEne", "duration": "16:00", "author": "黑马程序员"}
]


LEVELS_DATA = [
    {"order_num": 1, "name": "Python入门村", "subtitle": "踏上编程之旅", "emoji": "🏠", "knowledge_point": "Python入门", "description": "欢迎来到Python世界！在这里你将了解编程是什么，写下你的第一行Python代码。", "is_boss_level": False, "prerequisites": "", "unlock_xp": 0},
    {"order_num": 2, "name": "变量小镇", "subtitle": "学会存储数据", "emoji": "📦", "knowledge_point": "变量", "description": "变量是编程的基础，学会用变量存储和操作数据，就像给每个数据贴上标签。", "is_boss_level": False, "prerequisites": "Python入门", "unlock_xp": 0},
    {"order_num": 3, "name": "数据类型森林", "subtitle": "认识各种数据", "emoji": "🌲", "knowledge_point": "数据类型", "description": "数字、文字、真假...不同的数据有不同的类型，了解它们才能正确操作。", "is_boss_level": False, "prerequisites": "变量", "unlock_xp": 20},
    {"order_num": 4, "name": "条件岔路口", "subtitle": "让程序做判断", "emoji": "🔀", "knowledge_point": "条件语句", "description": "程序也需要做选择！学会if-else，让程序根据情况做出不同反应。", "is_boss_level": False, "prerequisites": "数据类型", "unlock_xp": 50},
    {"order_num": 5, "name": "循环草原", "subtitle": "重复执行的魔法", "emoji": "🔄", "knowledge_point": "循环基础", "description": "计算机最擅长重复工作，for和while循环帮你解放双手！", "is_boss_level": False, "prerequisites": "条件语句", "unlock_xp": 80},
    {"order_num": 6, "name": "循环试炼场", "subtitle": "break与continue", "emoji": "⚡", "knowledge_point": "循环进阶", "description": "掌握循环的高级技巧，学会控制循环的流程，挑战更复杂的问题！", "is_boss_level": False, "prerequisites": "循环基础", "unlock_xp": 120},
    {"order_num": 7, "name": "循环Boss关", "subtitle": "击败循环守卫", "emoji": "🐉", "knowledge_point": "循环进阶", "description": "Boss挑战！用你学到的循环知识解决实际问题，通过试炼解锁新区域。", "is_boss_level": True, "prerequisites": "循环进阶", "unlock_xp": 150},
    {"order_num": 8, "name": "函数城堡", "subtitle": "代码的积木块", "emoji": "🏰", "knowledge_point": "函数入门", "description": "学会定义函数，把代码封装成可复用的积木块，让你的程序更整洁！", "is_boss_level": False, "prerequisites": "循环进阶", "unlock_xp": 200},
    {"order_num": 9, "name": "函数Boss关", "subtitle": "击败函数魔王", "emoji": "👹", "knowledge_point": "函数入门", "description": "Boss挑战！用你掌握的函数知识解决综合难题，证明你的函数功力！", "is_boss_level": True, "prerequisites": "函数入门", "unlock_xp": 250},
    {"order_num": 10, "name": "字符串工坊", "subtitle": "玩转文字处理", "emoji": "🔤", "knowledge_point": "字符串与切片", "description": "字符串是编程中最常用的数据类型之一。学会切片、格式化、和字符串方法，优雅地处理各种文字数据。", "is_boss_level": False, "prerequisites": "函数入门", "unlock_xp": 280},
    {"order_num": 11, "name": "列表字典要塞", "subtitle": "容纳万千数据", "emoji": "🏗️", "knowledge_point": "列表与字典", "description": "列表、字典、元组、集合——Python的四大容器。学会组织和管理大量数据，为后续算法和数据处理打下基础。", "is_boss_level": False, "prerequisites": "字符串与切片", "unlock_xp": 350},
    {"order_num": 12, "name": "数据结构Boss", "subtitle": "征服数据要塞", "emoji": "🐲", "knowledge_point": "列表与字典", "description": "Boss挑战！综合运用列表和字典解决复杂的实际数据处理问题！", "is_boss_level": True, "prerequisites": "列表与字典", "unlock_xp": 450},
    {"order_num": 13, "name": "文件档案馆", "subtitle": "读写文件", "emoji": "📁", "knowledge_point": "文件IO", "description": "程序不能只活在内存里！学会读写文件、处理路径，让你的数据永久保存。", "is_boss_level": False, "prerequisites": "列表与字典", "unlock_xp": 500},
    {"order_num": 14, "name": "异常迷宫", "subtitle": "处理错误", "emoji": "🛡️", "knowledge_point": "异常处理", "description": "程序总会出错，关键是优雅地处理。学会try/except，让你的程序不会因为一个错误就崩溃。", "is_boss_level": False, "prerequisites": "文件IO", "unlock_xp": 580},
    {"order_num": 15, "name": "模块工坊", "subtitle": "复用与封装", "emoji": "🧩", "knowledge_point": "模块与包", "description": "不要再重复造轮子！学会导入标准库和第三方模块，用pip安装强大的扩展包。", "is_boss_level": False, "prerequisites": "异常处理", "unlock_xp": 650},
    {"order_num": 16, "name": "面向对象圣殿", "subtitle": "从入门到架构", "emoji": "🏛️", "knowledge_point": "面向对象基础", "description": "面向对象是编程的核心思想。学会定义类、创建对象、使用继承和多态，写出更优雅的架构。", "is_boss_level": False, "prerequisites": "模块与包", "unlock_xp": 750},
    {"order_num": 17, "name": "终极Boss：编程大师", "subtitle": "Python之路的最终试炼", "emoji": "👑", "knowledge_point": "面向对象基础", "description": "终极Boss挑战！综合运用你学到的所有Python知识，完成最后的试炼，成为真正的Python编程大师！", "is_boss_level": True, "prerequisites": "面向对象基础", "unlock_xp": 900},
]


def _fix_keys(data_list, key_map):
    result = []
    for item in data_list:
        fixed = {}
        for k, v in item.items():
            fixed[key_map.get(k, k)] = v
        result.append(fixed)
    return result


def seed_lessons(db: Session):
    existing_count = db.query(Lesson).count()
    if existing_count > 0:
        print(f"[seed] 课程讲解已存在({existing_count}条)，跳过")
        return

    # 优先从教材提取的 JSON 文件导入
    import data_init.import_lessons as imp
    imp.import_lessons(dry_run=False)


def seed_questions(db: Session):
    existing_count = db.query(Question).count()
    if existing_count > 0:
        print(f"[seed] 题库已存在({existing_count}条)，跳过")
        return

    # 优先从教材提取的 JSON 文件导入
    import data_init.import_questions as imp
    imp.import_questions(dry_run=False)


def seed_videos(db: Session):
    existing_count = db.query(Video).count()
    if existing_count > 0:
        print(f"[seed] 视频库已存在({existing_count}条)，跳过")
        return

    # 统一映射中文值
    DIFF_MAP = {"入门": "beginner", "基础": "intermediate", "进阶": "advanced"}
    TYPE_MAP = {"讲解": "explanation", "实战": "practice", "习题解析": "practice"}

    key_map = {"kp": "knowledge_point"}
    for v_data in _fix_keys(VIDEOS_DATA, key_map):
        # 规范化 difficulty / video_type
        diff = v_data.get("difficulty", "beginner")
        vtype = v_data.get("video_type", "explanation")
        v_data["difficulty"] = DIFF_MAP.get(diff, diff)
        v_data["video_type"] = TYPE_MAP.get(vtype, vtype)
        video = Video(**v_data)
        db.add(video)
    db.commit()
    print(f"[seed] 从 VIDEOS_DATA 插入了{len(VIDEOS_DATA)}条视频")

    # 也导入 data_init/videos/ 目录下的补充 JSON 文件
    _seed_supplemental_videos(db)


def _seed_supplemental_videos(db: Session):
    """从 data_init/videos/*.json 导入补充视频，支持中文值映射"""
    import json as _json
    import data_init.seed_videos_from_list as _seeder
    from models.video import Video as _Video

    videos_dir = Path(__file__).resolve().parent / "videos"
    if not videos_dir.exists():
        print("[seed] videos/ 目录不存在，跳过补充视频导入")
        return

    # 中文值 → 英文值映射
    DIFFICULTY_MAP = {"入门": "beginner", "基础": "intermediate", "进阶": "advanced"}
    TYPE_MAP = {"讲解": "explanation", "实战": "practice", "习题解析": "practice"}

    existing_bvs = set()
    for v in db.query(_Video).all():
        if v.url:
            for prefix in ("https://www.bilibili.com/video/BV", "https://www.bilibili.com/video/bv"):
                if v.url.startswith(prefix):
                    existing_bvs.add(v.url[len(prefix):].upper().rstrip("/"))
                    break

    total_inserted = 0
    json_files = sorted(videos_dir.glob("*.json"))
    for jf in json_files:
        try:
            raw = _json.loads(jf.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"[seed]   ⚠ 无法读取 {jf.name}: {e}")
            continue
        if not isinstance(raw, list):
            continue

        for item in raw:
            kp = (item.get("kp") or "").strip()
            title = (item.get("title") or "").strip()
            if not kp or not title:
                continue

            # 1) bv_id 优先；2) url 里抽出 BV 号
            bv = ""
            if item.get("bv_id"):
                bv = item["bv_id"].strip().upper()
                if not bv.lower().startswith("bv"):
                    bv = "BV" + bv
            elif item.get("url"):
                import re
                m = re.search(r"[Bb][Vv][0-9A-Za-z]+", item["url"])
                if m:
                    bv = m.group(0).upper()

            # 按 BV 号自动生成 URL
            url = f"https://www.bilibili.com/video/{bv}" if bv else item.get("url", "")

            if bv and bv.upper().lstrip("BV") in existing_bvs:
                continue  # 已存在，跳过

            duration = (item.get("duration") or "").strip()
            author = (item.get("author") or "").strip()

            raw_diff = (item.get("difficulty") or "基础").strip()
            difficulty = DIFFICULTY_MAP.get(raw_diff, "intermediate")

            raw_type = (item.get("video_type") or "讲解").strip()
            video_type = TYPE_MAP.get(raw_type, "explanation")

            video = _Video(
                knowledge_point=kp,
                title=title,
                url=url,
                duration=duration,
                author=author,
                difficulty=difficulty,
                video_type=video_type,
            )
            db.add(video)
            if bv:
                existing_bvs.add(bv.upper().lstrip("BV"))
            total_inserted += 1

    if total_inserted > 0:
        db.commit()
        print(f"[seed] 从补充 JSON 文件插入了{total_inserted}条视频")


def seed_levels(db: Session):
    existing = {l.order_num for l in db.query(LevelTemplate).all()}
    to_add = [l for l in LEVELS_DATA if l["order_num"] not in existing]
    if not to_add:
        print(f"[seed] 关卡模板已存在({len(existing)}条)，跳过")
        return

    for level_data in to_add:
        level = LevelTemplate(**level_data)
        db.add(level)
    db.commit()
    print(f"[seed] 插入了{len(to_add)}个关卡模板（总数 {len(existing) + len(to_add)}）")


def seed_all(db: Session):
    print("=" * 50)
    print("开始初始化种子数据...")
    print("=" * 50)
    seed_lessons(db)
    seed_questions(db)
    seed_videos(db)
    seed_levels(db)
    print("=" * 50)
    print("种子数据初始化完成！")
    print("=" * 50)
