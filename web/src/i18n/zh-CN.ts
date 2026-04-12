const zhCN: Record<string, string> = {
  // Auth
  login: '登录',
  register: '注册',
  username: '用户名',
  password: '密码',
  invite_code: '邀请码',
  submit: '提交',
  login_success: '登录成功',
  register_success: '注册成功',
  invalid_credentials: '用户名或密码错误',
  invalid_invite_code: '邀请码无效',
  username_exists: '用户名已存在',
  no_account: '没有账号？去注册',
  have_account: '已有账号？去登录',

  // Dashboard
  projects: '项目列表',
  create_project: '创建项目',
  project_name: '项目名称',
  script: '剧本',
  delete_project: '删除项目',
  confirm_delete: '确认删除？此操作不可撤销。',
  no_projects: '暂无项目，点击上方按钮创建',
  created_at: '创建时间',
  scenes_progress: '场景进度',

  // Characters
  characters: '角色管理',
  character_name: '角色名称',
  description: '描述',
  reference_images: '参考图片',
  add_character: '添加角色',
  edit_character: '编辑角色',
  delete_character: '删除角色',
  enter_workspace: '进入工作台',
  upload_image: '上传图片',
  no_characters: '暂无角色，请先添加',

  // Workspace
  storyboard: '分镜',
  scene_images: '场景图片',
  dialogue: '对白',
  video_prompts: '视频提示词',
  video: '视频',
  generate: '生成',
  regenerate: '重新生成',
  regenerate_storyboard: '重新生成分镜',
  edit_script: '编辑剧本',
  reset: '重置',
  save: '保存',
  cancel: '取消',

  // Status
  not_started: '未开始',
  in_progress: '进行中',
  completed: '已完成',
  failed: '失败',
  locked: '锁定',
  complete_step_first: '请先完成上一步',

  // Categories
  categories_title: '类别管理',
  create_category: '创建类别',
  category_name: '类别名称',
  delete_category: '删除类别',
  no_categories: '暂无类别，点击上方按钮创建',
  knowledge_summary: '知识库概览',
  experience_entries: '经验条目',
  last_review: '上次审查',
  select_category: '选择类别',
  brainstorm: '创意引导',
  start_brainstorm: '开始引导对话',
  generate_storyboard_btn: '生成分镜',
  reference_text: '参考台词文本',
  adaptation_notes: '改编笔记',
  send: '发送',
  no_category_hint: '请先在类别管理页面创建一个类别',

  // Common
  loading: '加载中...',
  error: '出错了',
  confirm: '确认',
  back: '返回',
  logout: '退出登录',
  app_title: 'AI 短剧生成器',
};

export default zhCN;
