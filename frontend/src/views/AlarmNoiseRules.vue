<!--
  AlarmNoiseRules.vue — G-031 (2026-05-20) 告警降噪规则配置 (v2: 抽屉式说明 + 简化 scope + 下拉)

  Phase C 修订 (2026-05-20 用户反馈):
    1. 规则说明用抽屉, 排版样式跟 HealthRules.vue 保持一致
    2. 当前是单项目部署 → scope 简化为 global + system 两级
    3. 系统级 → 下拉选项目内的系统 (NfSelect)
    4. 告警码白名单用下拉多选 (inline multi-select 模式, 同 AlarmRuleTemplates)
-->
<template>
  <div class="anr-page">

    <!-- 顶部工具栏 -->
    <div class="anr-toolbar">
      <button class="btn-primary" @click="openCreate">
        <Plus :size="14" /> 新建降噪规则
      </button>
      <NfSelect v-model="filterType" :options="typeFilterOptions" placeholder="全部类型" compact class="anr-filter" />
      <NfSelect v-model="filterScope" :options="scopeFilterOptions" placeholder="全部范围" compact class="anr-filter" />
      <NfSelect v-model="filterEnabled" :options="enabledFilterOptions" placeholder="全部状态" compact class="anr-filter" />
      <div class="anr-toolbar-spacer"></div>
      <button class="btn-link" @click="docDrawerOpen = true">
        <Info :size="14" /> 降噪规则说明
      </button>
    </div>

    <!-- 规则列表 -->
    <div class="anr-list">
      <div v-if="loading" class="anr-empty">加载中...</div>
      <div v-else-if="filteredRules.length === 0" class="anr-empty">
        <Layers :size="48" />
        <p>暂无降噪规则</p>
        <button class="btn-primary" @click="openCreate">新建第一条</button>
      </div>
      <table v-else class="anr-table">
        <thead>
          <tr>
            <th style="width:60px">优先级</th>
            <th>名称</th>
            <th style="width:88px">类型</th>
            <th>作用范围</th>
            <th style="width:64px">健康度</th>
            <th style="width:88px">状态</th>
            <th style="width:88px">近 7 日命中</th>
            <th style="width:160px;text-align:right">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in filteredRules" :key="r.id" :class="{ 'row-disabled': !r.enabled }">
            <td class="td-pri">{{ r.priority }}</td>
            <td>
              <div class="row-name">{{ r.name }}</div>
              <div v-if="r.description" class="row-desc">{{ r.description }}</div>
            </td>
            <td>
              <span class="type-tag" :class="'type-' + r.rule_type">{{ typeLabel(r.rule_type) }}</span>
            </td>
            <td>
              <span class="scope-tag">{{ scopeText(r) }}</span>
            </td>
            <td>
              <span v-if="r.exclude_from_health" class="badge-warn">不算分</span>
              <span v-else class="badge-mut">算分</span>
            </td>
            <td>
              <button class="toggle-pill" :class="{ on: r.enabled }" @click="toggleEnabled(r)">
                {{ r.enabled ? '启用' : '禁用' }}
              </button>
            </td>
            <td class="td-hit">{{ r.hit_count_7d || 0 }}</td>
            <td class="td-actions">
              <button class="btn-link" @click="openEdit(r)" title="编辑">
                <Pencil :size="14" />
              </button>
              <button class="btn-link" @click="openAffected(r)" title="查看命中告警">
                <Eye :size="14" />
              </button>
              <button class="btn-link" @click="duplicate(r)" title="复制">
                <Copy :size="14" />
              </button>
              <button class="btn-link danger" @click="askDelete(r)" title="删除">
                <Trash2 :size="14" />
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- ───────── 编辑器抽屉 ───────── -->
    <Teleport to="body">
      <transition name="anr-drawer-fade">
        <div v-if="editing" class="anr-drawer-mask" @click.self="cancelEdit">
          <div class="anr-drawer">
            <div class="drawer-head">
              <h3>{{ editing.id ? '编辑降噪规则' : '新建降噪规则' }}</h3>
              <button class="btn-icon" @click="cancelEdit"><X :size="16" /></button>
            </div>

            <div class="drawer-body">
              <div class="form-section">
                <div class="form-section-title">基本信息</div>
                <div class="form-row">
                  <label class="form-label">规则名称 <span class="required">*</span></label>
                  <input v-model="editing.name" class="form-input" placeholder="例: 信道机驻波抖动抑制" maxlength="100" />
                </div>
                <div class="form-row">
                  <label class="form-label">描述</label>
                  <textarea v-model="editing.description" class="form-input" rows="2" placeholder="(可选) 说明这条规则的目的与使用场景"></textarea>
                </div>
                <div class="form-row form-row-2">
                  <div>
                    <label class="form-label">规则类型 <span class="required">*</span></label>
                    <NfSelect v-model="editing.rule_type" :options="typeOptions" />
                    <div class="form-hint">{{ typeHint(editing.rule_type) }}</div>
                  </div>
                  <div>
                    <label class="form-label">优先级</label>
                    <input v-model.number="editing.priority" type="number" min="1" max="999" class="form-input" />
                    <div class="form-hint">数字越小越优先, 默认 100</div>
                  </div>
                </div>
              </div>

              <div class="form-section">
                <div class="form-section-title">作用范围</div>
                <div class="form-row">
                  <label class="form-label">范围类型</label>
                  <div class="radio-group">
                    <label v-for="opt in scopeTypeOptions" :key="opt.value" class="radio-pill">
                      <input type="radio" v-model="editing.scope_type" :value="opt.value" />
                      <span>{{ opt.label }}</span>
                    </label>
                  </div>
                </div>
                <div v-if="editing.scope_type === 'system'" class="form-row">
                  <label class="form-label">选择系统 <span class="required">*</span></label>
                  <NfSelect v-model="editingScopeSysStr" :options="systemSelectOptions" placeholder="— 请选择系统 —" />
                  <div class="form-hint">仅对该系统下的告警生效</div>
                </div>

                <!-- 告警码白名单 inline multi-select -->
                <div class="form-row">
                  <label class="form-label">告警码白名单</label>
                  <div class="multi-select" ref="codesSelectRef">
                    <div class="multi-trigger" :class="{ active: codesPanelOpen }" @click.stop="codesPanelOpen = !codesPanelOpen">
                      <span v-for="c in editing.alarm_codes || []" :key="c" class="ms-chip">
                        {{ c }}<span class="ms-x" @click.stop="toggleCode(c)">×</span>
                      </span>
                      <span v-if="!(editing.alarm_codes || []).length" class="ms-ph">
                        {{ editing.rule_type === 'correlation' ? '必填: 选择哪些告警码走关联抑制' : '留空 = 全部告警码' }}
                      </span>
                      <span class="ms-caret">▾</span>
                    </div>
                    <div v-if="codesPanelOpen" class="multi-panel">
                      <input v-model="codesFilterKw" class="multi-search" placeholder="搜索告警码或名称..." @click.stop />
                      <div v-if="applicableNote" class="applicable-note">{{ applicableNote }} <span v-if="applicableSysCount">(涉及 {{ applicableSysCount }} 个系统)</span></div>
                      <div v-if="!filteredCodes.length" class="muted center pad">无匹配</div>
                      <div
                        v-for="c in filteredCodes" :key="c.code"
                        class="multi-opt"
                        :class="{ active: (editing.alarm_codes || []).includes(c.code) }"
                        @click="toggleCode(c.code)"
                      >
                        <span class="ms-check">{{ (editing.alarm_codes || []).includes(c.code) ? '✓' : '' }}</span>
                        <code class="ms-code">{{ c.code }}</code>
                        <span class="ms-name">{{ c.name }}</span>
                        <span v-if="c.has_event && c.has_parameter" class="trig-tag trig-both">事件+参数</span>
                        <span v-else-if="c.has_parameter" class="trig-tag trig-param">参数</span>
                        <span v-else class="trig-tag trig-event">事件</span>
                      </div>
                    </div>
                  </div>
                  <div class="form-hint">
                    <span v-if="editing.rule_type === 'correlation'" class="hint-warn">关联抑制必须显式列出哪些告警码走关联</span>
                    <span v-else>留空 = 范围内所有告警都纳入降噪判定</span>
                  </div>
                </div>
              </div>

              <!-- 按 type 切换的参数 -->
              <div class="form-section">
                <div class="form-section-title">{{ typeLabel(editing.rule_type) }} 参数</div>

                <template v-if="editing.rule_type === 'flapping'">
                  <div class="form-row form-row-2">
                    <div>
                      <label class="form-label">时间窗口 (秒)</label>
                      <input v-model.number="paramsLocal.window_sec" type="number" min="10" class="form-input" placeholder="默认 600 (10 分钟)" />
                    </div>
                    <div>
                      <label class="form-label">翻转次数阈值</label>
                      <input v-model.number="paramsLocal.flip_threshold" type="number" min="2" class="form-input" placeholder="默认 3" />
                    </div>
                  </div>
                  <div class="form-hint">含义: 同一设备同一告警码在窗口内出现/恢复反复切换达到阈值次数后, 后续告警视为抖动屏蔽</div>
                </template>

                <template v-else-if="editing.rule_type === 'storm'">
                  <div class="form-row form-row-2">
                    <div>
                      <label class="form-label">时间窗口 (秒)</label>
                      <input v-model.number="paramsLocal.window_sec" type="number" min="5" class="form-input" placeholder="默认 60" />
                    </div>
                    <div>
                      <label class="form-label">条数阈值</label>
                      <input v-model.number="paramsLocal.count_threshold" type="number" min="2" class="form-input" placeholder="默认 10" />
                    </div>
                  </div>
                  <div class="form-hint">含义: 同一系统同一告警码在窗口内达到阈值后, 后续上报视为风暴抑制 (首批告警放行)</div>
                </template>

                <template v-else-if="editing.rule_type === 'maintenance'">
                  <div class="form-row form-row-2">
                    <div>
                      <label class="form-label">起始时间 <span class="required">*</span></label>
                      <input v-model="winLocal.start_at" type="datetime-local" class="form-input" />
                    </div>
                    <div>
                      <label class="form-label">结束时间 <span class="required">*</span></label>
                      <input v-model="winLocal.end_at" type="datetime-local" class="form-input" />
                    </div>
                  </div>
                  <div class="form-row">
                    <label class="form-label">备注</label>
                    <input v-model="winLocal.note" class="form-input" placeholder="(可选) 例: 5/22 夜间割接" />
                  </div>
                  <div class="form-hint">含义: 在指定时间段内, 范围内所有告警都被屏蔽; 窗口结束后 1 分钟自动恢复</div>
                </template>

                <template v-else-if="editing.rule_type === 'silence'">
                  <div class="form-row">
                    <label class="form-label">静默模式</label>
                    <div class="radio-group">
                      <label class="radio-pill">
                        <input type="radio" v-model="silenceMode" value="absolute" />
                        <span>绝对时间</span>
                      </label>
                      <label class="radio-pill">
                        <input type="radio" v-model="silenceMode" value="daily" />
                        <span>每日时段</span>
                      </label>
                    </div>
                  </div>
                  <div v-if="silenceMode === 'absolute'" class="form-row">
                    <label class="form-label">截止到 <span class="required">*</span></label>
                    <input v-model="paramsLocal.absolute_until" type="datetime-local" class="form-input" />
                    <div class="form-hint">从现在到这个时间点之间, 范围内的告警都被屏蔽</div>
                  </div>
                  <div v-else class="form-row form-row-2">
                    <div>
                      <label class="form-label">每日开始 (HH:MM)</label>
                      <input v-model="paramsLocal.daily_start" class="form-input" placeholder="00:00" />
                    </div>
                    <div>
                      <label class="form-label">每日结束 (HH:MM)</label>
                      <input v-model="paramsLocal.daily_end" class="form-input" placeholder="06:00" />
                    </div>
                  </div>
                </template>

                <template v-else-if="editing.rule_type === 'correlation'">
                  <div class="form-hint">
                    <b>无须额外参数</b>. 系统会在告警入库时检查"该设备的父级是否有同名单内的活跃告警", 如有则视为派生.
                    <br>请在上方<b>告警码白名单</b>列出哪些告警码走关联抑制 (例如所有"离线/掉线"类的码).
                  </div>
                </template>

                <template v-else-if="editing.rule_type === 'rate_limit'">
                  <div class="form-row">
                    <label class="form-label">累计阈值 (次)</label>
                    <input v-model.number="paramsLocal.count_threshold" type="number" min="1" class="form-input" placeholder="默认 100" />
                  </div>
                  <div class="form-hint">含义: 同一台设备同一告警码累计达到阈值次数后, 后续不再通知 (告警仍入库)</div>
                </template>
              </div>

              <div class="form-section">
                <div class="form-section-title">健康度联动</div>
                <label class="check-row">
                  <input type="checkbox" v-model="editing.exclude_from_health" />
                  <span><b>排除出健康度算分</b> (推荐勾选). 命中此规则的告警将不参与项目/系统/设备的健康度评估.</span>
                </label>
                <label class="check-row">
                  <input type="checkbox" v-model="editing.enabled" />
                  <span><b>启用规则</b>. 取消勾选 = 规则保留但不生效 (可随时切换)</span>
                </label>
              </div>
            </div>

            <div class="drawer-foot">
              <button class="btn-link" @click="doPreview" :disabled="!editing.id">
                <Eye :size="14" /> 预览近 7 日命中
              </button>
              <div class="spacer"></div>
              <button class="btn-secondary" @click="cancelEdit">取消</button>
              <button class="btn-primary" @click="doSave" :disabled="saving">
                {{ saving ? '保存中...' : (editing.id ? '保存修改' : '创建规则') }}
              </button>
            </div>
          </div>
        </div>
      </transition>
    </Teleport>

    <!-- ───────── 降噪规则说明抽屉 (跟 HealthRules.vue 风格一致) ───────── -->
    <Teleport to="body">
      <div v-if="docDrawerOpen" class="doc-mask" @click="docDrawerOpen = false">
        <aside class="doc-drawer" @click.stop>
          <header class="doc-head">
            <h3>降噪规则说明</h3>
            <button class="doc-close" @click="docDrawerOpen = false">×</button>
          </header>
          <div class="doc-body">
            <p class="doc-intro">
              告警降噪用来 <b>过滤掉用户不该被打扰的告警噪声</b>, 让真正需要关注的事件被看见.
              被降噪屏蔽的告警依旧会完整入库 (留作审计回看), 但默认不出现在告警列表, 也不参与健康度算分.
            </p>

            <h4>一、为什么需要告警降噪</h4>
            <p>设备运行中经常会出现以下情形:</p>
            <ul>
              <li>同一台设备反复"出现 → 恢复 → 出现 → 恢复" —— 多数是临界值附近抖动</li>
              <li>网关一次掉线, 下挂的几十台设备同时报"离线" —— 根因是网关, 不必每台都告警</li>
              <li>计划维护时段, 设备主动重启会触发大量告警 —— 这些不是真问题</li>
              <li>已知坏掉但暂不维修的设备, 告警一直在响 —— 干扰真正的新告警识别</li>
            </ul>
            <p>降噪规则正是用来识别和过滤这些"噪声"的.</p>

            <h4>二、六种降噪方式</h4>
            <table class="doc-table">
              <thead><tr><th style="width:78px">方式</th><th>含义</th></tr></thead>
              <tbody>
                <tr><td><b>抖动抑制</b></td><td>同一台设备同一类告警在短时间内反复出现/恢复, 视为抖动 (临界值波动、链路偶发掉包)</td></tr>
                <tr><td><b>风暴抑制</b></td><td>一个事件同时触发大量同类告警, 只保留首条, 其余视为风暴 (网关重启造成多设备齐告)</td></tr>
                <tr><td><b>维护窗口</b></td><td>指定一个时间段, 期间产生的告警全部屏蔽 (计划检修、批量升级、夜间割接)</td></tr>
                <tr><td><b>设备静默</b></td><td>指定时段静默告警 (调试中或已知失效的设备, 避免持续打扰)</td></tr>
                <tr><td><b>关联抑制</b></td><td>父级设备已经在告警时, 子设备的同类告警视为派生 (网关断网, 下挂远端机不再重复告)</td></tr>
                <tr><td><b>重复抑制</b></td><td>同一台设备同一类告警累计达到阈值后不再通知 (长期未处理的旧告警, 避免反复打扰)</td></tr>
              </tbody>
            </table>
            <p>每条规则只用其中<b>一种方式</b>, 通过参数定义具体触发条件 (如"10 分钟内翻转 3 次"、"60 秒内同事件超过 10 条"等).</p>

            <h4>三、规则的作用范围</h4>
            <p>每条规则可以选择:</p>
            <ul>
              <li><b>全局</b>: 所有系统所有设备都生效</li>
              <li><b>系统级</b>: 只对指定系统 (例如"3 号楼信号覆盖系统") 内的告警生效</li>
            </ul>
            <p>另可叠加<b>告警码白名单</b> (只对名单内的告警码生效) 进一步限定范围.</p>
            <p><b>关联抑制必须填告警码白名单</b>, 否则系统不知道哪些类型走父子关联.</p>

            <h4>四、降噪与健康度的关系</h4>
            <p>被降噪屏蔽的告警<b>默认不计入健康度算分</b> (规则编辑时可取消勾选). 意义:</p>
            <ul>
              <li><b>抖动告警</b>不再让分数反复跳动</li>
              <li><b>风暴告警</b>不会让某个系统瞬间从 90 分跌到 30 分</li>
              <li><b>维护期告警</b>不污染当天的健康度曲线</li>
              <li><b>关联抑制</b>的子设备告警不重复扣分 (一次故障扣一次, 而不是 N 倍)</li>
            </ul>

            <h4>五、规则变更后的生效时间</h4>
            <p><b>当前发生的告警</b>: 规则保存的瞬间立即生效, 数秒内反映到健康度分数:</p>
            <ul>
              <li>新增/启用规则 → 几秒内, 命中的活跃告警被打标, 退出健康度参与</li>
              <li>修改规则参数 → 几秒内重新评估所有活跃告警, 命中/解除自动调整</li>
              <li>禁用或删除规则 → 几秒内, 原本被它屏蔽的告警恢复可见, 重新计入健康度</li>
            </ul>
            <p>
              <b>历史健康度曲线不会被改写</b> —— 已经过去的分数代表"那一刻的事实", 启用降噪不会回溯修改历史.
              前端时序图会用一条竖线标识"降噪启用时刻", 提醒查看者前后口径不同.
            </p>

            <h4>六、维护窗口结束后告警怎样恢复</h4>
            <p>
              维护窗口设定了起止时间, 窗口<b>结束后 1 分钟内</b>, 该规则原本屏蔽的告警会自动恢复可见、自动重新计入健康度.
              如果窗口结束时设备还在持续告警 (未恢复正常), 这些告警就会重新出现, 提醒用户检修维护并未让设备恢复正常.
            </p>

            <h4>七、被屏蔽的告警在哪里查</h4>
            <p>告警列表页提供了三种视图: <b>未屏蔽</b> (默认) / <b>全部</b> / <b>已屏蔽</b>.</p>
            <p>每条被屏蔽的告警都会记录是被哪条规则屏蔽的, 鼠标悬停在标签上能看到规则名称, 点击可跳到规则编辑页. 关联抑制类还会显示"指向根因告警 #编号", 方便追溯.</p>

            <h4>八、实际操作建议</h4>
            <ol>
              <li><b>先不启用, 观察一段时间</b>: 新规则可以先建为"禁用", 在"预览"里查看近 7 天会屏蔽多少条, 确认符合预期再启用</li>
              <li><b>优先级不要乱设</b>: 多条规则同时命中时, 按优先级 (数字越小越优先) 取首条, 默认值 100 适合大多数场景</li>
              <li><b>从小范围试</b>: 先按"系统级"建规则, 看效果后再考虑提升到"全局"</li>
              <li><b>维护窗口要留时间余量</b>: 计划检修 2 小时, 建议窗口设 3 小时, 避免实际超时后又开始告警</li>
              <li><b>关联抑制慎用</b>: 只有当父子设备故障语义明确时才开 (例如远端机依赖近端机), 一定要填写告警码白名单</li>
            </ol>
          </div>
        </aside>
      </div>
    </Teleport>

    <!-- 预览结果 mini modal -->
    <Teleport to="body">
      <transition name="anr-drawer-fade">
        <div v-if="previewResult" class="anr-mini-mask" @click.self="previewResult = null">
          <div class="anr-mini">
            <div class="drawer-head">
              <h3>预览: 近 7 日命中估算</h3>
              <button class="btn-icon" @click="previewResult = null"><X :size="16" /></button>
            </div>
            <div class="mini-body">
              <p>规则: <b>{{ previewResult.name }}</b></p>
              <p>近 {{ previewResult.days }} 天范围内告警总数: <b>{{ previewResult.total_alarms_in_scope }}</b> 条</p>
              <p class="muted">{{ previewResult.note }}</p>
            </div>
          </div>
        </div>
      </transition>
    </Teleport>

    <!-- 命中告警 modal -->
    <Teleport to="body">
      <transition name="anr-drawer-fade">
        <div v-if="affectedShow" class="anr-mini-mask" @click.self="affectedShow = false">
          <div class="anr-mini big">
            <div class="drawer-head">
              <h3>命中告警: {{ affectedRule?.name }} (近 7 日)</h3>
              <button class="btn-icon" @click="affectedShow = false"><X :size="16" /></button>
            </div>
            <div class="mini-body">
              <p v-if="affectedList.length === 0" class="muted">近 7 日无命中</p>
              <table v-else class="data-table">
                <thead>
                  <tr>
                    <th>告警 ID</th>
                    <th>设备 ID</th>
                    <th>告警码</th>
                    <th>名称</th>
                    <th>发生时间</th>
                    <th>当前状态</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="a in affectedList" :key="a.id">
                    <td>#{{ a.id }}</td>
                    <td>{{ a.device_id }}</td>
                    <td><code>{{ a.alarm_type }}</code></td>
                    <td>{{ a.alarm_name }}</td>
                    <td>{{ fmtTime(a.created_at) }}</td>
                    <td>{{ statusLabel(a.status) }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </transition>
    </Teleport>

    <NfConfirm
      :visible="confirmDel.visible"
      :title="confirmDel.title"
      :message="confirmDel.message"
      confirm-text="确认删除"
      @confirm="doDelete"
      @cancel="confirmDel.visible = false"
    />
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { Plus, Pencil, Trash2, X, Layers, Copy, Eye, Info } from 'lucide-vue-next'
import { api } from '../api'
import NfSelect from '../components/NfSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'

// ─── state ───────────────────────────────────────────────────────────
const loading = ref(false)
const rules = ref([])
const docDrawerOpen = ref(false)

const filterType = ref('')
const filterScope = ref('')
const filterEnabled = ref('')

const editing = ref(null)
const paramsLocal = reactive({})
const winLocal = reactive({ start_at: '', end_at: '', note: '' })
const silenceMode = ref('absolute')
const saving = ref(false)

const systems = ref([])         // C 修订: 系统级 scope 用
const alarmCodes = ref([])      // C 修订: 告警码白名单多选
const applicableNote = ref('')
const applicableSysCount = ref(0)

// 告警码多选下拉
const codesSelectRef = ref(null)
const codesPanelOpen = ref(false)
const codesFilterKw = ref('')

const previewResult = ref(null)

const affectedShow = ref(false)
const affectedRule = ref(null)
const affectedList = ref([])

const confirmDel = reactive({ visible: false, title: '', message: '', targetId: null })

// ─── options ─────────────────────────────────────────────────────────
const typeOptions = [
  { value: 'flapping', label: '抖动抑制' },
  { value: 'storm', label: '风暴抑制' },
  { value: 'maintenance', label: '维护窗口' },
  { value: 'silence', label: '设备静默' },
  { value: 'correlation', label: '关联抑制' },
  { value: 'rate_limit', label: '重复抑制' },
]
const typeFilterOptions = [{ value: '', label: '全部类型' }, ...typeOptions]

// C 修订: 仅 global + system 两级
const scopeTypeOptions = [
  { value: 'global', label: '全局' },
  { value: 'system', label: '系统级' },
]
const scopeFilterOptions = [{ value: '', label: '全部范围' }, ...scopeTypeOptions]

const enabledFilterOptions = [
  { value: '', label: '全部状态' },
  { value: 'true', label: '已启用' },
  { value: 'false', label: '已禁用' },
]

// 系统下拉选项
const systemSelectOptions = computed(() => [
  ...(systems.value || []).map(s => ({ value: String(s.id), label: `${s.name}${s.code ? ' (' + s.code + ')' : ''}` })),
])

// 把 editing.scope_id (number) 跟 NfSelect 的 string value 互转
const editingScopeSysStr = computed({
  get() { return editing.value?.scope_id ? String(editing.value.scope_id) : '' },
  set(v) { if (editing.value) editing.value.scope_id = v ? Number(v) : null },
})

// ─── computed ────────────────────────────────────────────────────────
const filteredRules = computed(() => {
  let list = rules.value
  if (filterType.value) list = list.filter(r => r.rule_type === filterType.value)
  if (filterScope.value) list = list.filter(r => r.scope_type === filterScope.value)
  if (filterEnabled.value === 'true') list = list.filter(r => r.enabled)
  if (filterEnabled.value === 'false') list = list.filter(r => !r.enabled)
  return list
})

const filteredCodes = computed(() => {
  const kw = codesFilterKw.value.trim().toLowerCase()
  if (!kw) return alarmCodes.value
  return alarmCodes.value.filter(c =>
    (c.code || '').toLowerCase().includes(kw) ||
    (c.name || '').toLowerCase().includes(kw)
  )
})

// ─── helpers ─────────────────────────────────────────────────────────
function typeLabel(t) {
  return (typeOptions.find(o => o.value === t) || {}).label || t
}
function typeHint(t) {
  const m = {
    flapping: '同设备同告警码翻转过频时屏蔽',
    storm: '同事件大量上报时只保留首批',
    maintenance: '指定时间段内全屏蔽',
    silence: '指定时段静默',
    correlation: '父告警在时, 子告警抑制 (必填告警码白名单)',
    rate_limit: '累计达到阈值后不再通知',
  }
  return m[t] || ''
}
function scopeTypeLabel(t) {
  return (scopeTypeOptions.find(o => o.value === t) || {}).label || t
}
function scopeText(r) {
  if (r.scope_type === 'global') return '全局'
  if (r.scope_type === 'system') {
    const s = systems.value.find(x => x.id === r.scope_id)
    return s ? `系统: ${s.name}` : `系统 #${r.scope_id}`
  }
  // 兼容旧数据 (project/device — 历史遗留, 显示原值)
  return `${scopeTypeLabel(r.scope_type)} · ID=${r.scope_id}`
}
function statusLabel(s) {
  return { pending: '待处理', processing: '处理中', handled: '已处理' }[s] || s
}
function fmtTime(s) {
  if (!s) return ''
  const d = new Date(s)
  return d.toLocaleString('zh-CN', { hour12: false })
}

function toggleCode(code) {
  if (!editing.value) return
  const codes = [...(editing.value.alarm_codes || [])]
  const i = codes.indexOf(code)
  if (i >= 0) codes.splice(i, 1)
  else codes.push(code)
  editing.value.alarm_codes = codes
}

// 多选 panel 点击外部关闭
function onDocClickForCodes(e) {
  if (!codesSelectRef.value) return
  if (!codesSelectRef.value.contains(e.target)) codesPanelOpen.value = false
}

// ─── data ────────────────────────────────────────────────────────────
async function loadRules() {
  loading.value = true
  try {
    const data = await api.get('/api/alarm-noise-rules')
    rules.value = data.items || []
  } catch (e) {
    console.error('load rules failed', e)
    rules.value = []
  } finally {
    loading.value = false
  }
}

async function loadSystems() {
  try {
    const data = await api.get('/api/systems')
    systems.value = Array.isArray(data) ? data : (data.items || [])
  } catch (e) {
    systems.value = []
  }
}

async function loadAlarmCodes() {
  // G-031 C 再修: 根据当前编辑 scope 动态拉告警规则模板里的码
  const sType = editing.value?.scope_type || 'global'
  const sId = editing.value?.scope_id
  try {
    const params = new URLSearchParams()
    params.set('scope_type', sType)
    if (sType === 'system' && sId) params.set('scope_id', String(sId))
    const data = await api.get(`/api/alarm-noise-rules/applicable-codes?${params.toString()}`)
    alarmCodes.value = data.items || []
    applicableNote.value = data.note || ''
    applicableSysCount.value = data.system_count || 0
  } catch (e) {
    alarmCodes.value = []
    applicableNote.value = '加载告警码失败'
  }
}

function _toLocalDatetime(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  const pad = n => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}
function _fromLocalDatetime(s) {
  if (!s) return null
  return new Date(s).toISOString()
}

function openCreate() {
  editing.value = {
    id: null, name: '', description: '',
    rule_type: 'flapping', scope_type: 'global', scope_id: null,
    alarm_codes: [], driver_version_id: null,
    params: {}, exclude_from_health: true, enabled: true, priority: 100,
  }
  Object.keys(paramsLocal).forEach(k => delete paramsLocal[k])
  Object.assign(paramsLocal, { window_sec: 600, flip_threshold: 3, count_threshold: 10 })
  winLocal.start_at = ''
  winLocal.end_at = ''
  winLocal.note = ''
  silenceMode.value = 'absolute'
  codesPanelOpen.value = false
  codesFilterKw.value = ''
  loadAlarmCodes()  // G-031 C 再修
}

async function openEdit(r) {
  try {
    const d = await api.get(`/api/alarm-noise-rules/${r.id}`)
    editing.value = { ...d, alarm_codes: [...(d.alarm_codes || [])] }
    Object.keys(paramsLocal).forEach(k => delete paramsLocal[k])
    Object.assign(paramsLocal, d.params || {})
    if (d.rule_type === 'maintenance' && (d.maintenance_windows || []).length > 0) {
      const w = d.maintenance_windows[0]
      winLocal.start_at = _toLocalDatetime(w.start_at)
      winLocal.end_at = _toLocalDatetime(w.end_at)
      winLocal.note = w.note || ''
    } else {
      winLocal.start_at = ''
      winLocal.end_at = ''
      winLocal.note = ''
    }
    if (d.rule_type === 'silence') {
      silenceMode.value = d.params?.absolute_until ? 'absolute' : 'daily'
    }
    codesPanelOpen.value = false
    codesFilterKw.value = ''
    loadAlarmCodes()  // G-031 C 再修
  } catch (e) {
    alert('加载规则失败: ' + (e?.message || e))
  }
}

function duplicate(r) {
  openEdit(r).then(() => {
    if (editing.value) {
      editing.value.id = null
      editing.value.name = (editing.value.name || '') + ' (副本)'
    }
  })
}

function cancelEdit() {
  editing.value = null
  saving.value = false
  codesPanelOpen.value = false
}

function _buildPayload() {
  const p = editing.value
  const payload = {
    name: p.name,
    description: p.description || '',
    rule_type: p.rule_type,
    scope_type: p.scope_type || 'global',
    scope_id: p.scope_type === 'global' ? null : (p.scope_id || null),
    alarm_codes: p.alarm_codes || [],
    driver_version_id: p.driver_version_id || null,
    params: { ...paramsLocal },
    exclude_from_health: !!p.exclude_from_health,
    enabled: !!p.enabled,
    priority: Number(p.priority) || 100,
  }
  if (p.rule_type === 'silence') {
    if (silenceMode.value === 'absolute') {
      delete payload.params.daily_start
      delete payload.params.daily_end
      payload.params.absolute_until = _fromLocalDatetime(paramsLocal.absolute_until)
    } else {
      delete payload.params.absolute_until
    }
  }
  if (p.rule_type === 'maintenance' && winLocal.start_at && winLocal.end_at) {
    payload.window = {
      start_at: _fromLocalDatetime(winLocal.start_at),
      end_at: _fromLocalDatetime(winLocal.end_at),
      note: winLocal.note || '',
    }
  }
  return payload
}

async function doSave() {
  if (!editing.value.name) {
    alert('请填写规则名称')
    return
  }
  if (editing.value.rule_type === 'correlation' && (editing.value.alarm_codes || []).length === 0) {
    alert('关联抑制规则必须填写告警码白名单')
    return
  }
  if (editing.value.scope_type === 'system' && !editing.value.scope_id) {
    alert('选择了系统级范围, 必须选择一个系统')
    return
  }
  if (editing.value.rule_type === 'maintenance' && !editing.value.id) {
    if (!winLocal.start_at || !winLocal.end_at) {
      alert('维护窗口必须填起止时间')
      return
    }
  }

  saving.value = true
  try {
    const payload = _buildPayload()
    if (editing.value.id) {
      await api.patch(`/api/alarm-noise-rules/${editing.value.id}`, payload)
    } else {
      await api.post('/api/alarm-noise-rules', payload)
    }
    await loadRules()
    cancelEdit()
  } catch (e) {
    alert('保存失败: ' + (e?.message || e))
  } finally {
    saving.value = false
  }
}

async function toggleEnabled(r) {
  try {
    await api.patch(`/api/alarm-noise-rules/${r.id}`, { enabled: !r.enabled })
    await loadRules()
  } catch (e) {
    alert('切换状态失败: ' + (e?.message || e))
  }
}

function askDelete(r) {
  confirmDel.visible = true
  confirmDel.title = '删除降噪规则'
  confirmDel.message = `确定删除规则 "${r.name}" 吗? 删除后该规则原本屏蔽的告警将恢复可见 (重新计入健康度).`
  confirmDel.targetId = r.id
}

async function doDelete() {
  const id = confirmDel.targetId
  confirmDel.visible = false
  try {
    await api.delete(`/api/alarm-noise-rules/${id}`)
    await loadRules()
  } catch (e) {
    alert('删除失败: ' + (e?.message || e))
  }
}

async function doPreview() {
  if (!editing.value?.id) return
  try {
    const d = await api.get(`/api/alarm-noise-rules/${editing.value.id}/preview?days=7`)
    previewResult.value = { ...d, name: editing.value.name }
  } catch (e) {
    alert('预览失败: ' + (e?.message || e))
  }
}

async function openAffected(r) {
  affectedRule.value = r
  affectedShow.value = true
  try {
    const d = await api.get(`/api/alarm-noise-rules/${r.id}/affected-alarms?days=7&limit=200`)
    affectedList.value = d.items || []
  } catch (e) {
    affectedList.value = []
  }
}

// ─── lifecycle ───────────────────────────────────────────────────────
onMounted(() => {
  loadRules()
  loadSystems()
  // G-031 C 再修: 初始先不加载 codes, editing 打开时才实足页况的涉及系统拿 code (省零 list 轻量)
  document.addEventListener('click', onDocClickForCodes)
})
onBeforeUnmount(() => {
  document.removeEventListener('click', onDocClickForCodes)
})

// G-031 C 再修: editing.scope_type / scope_id 变化时重新拉告警码
watch(() => [editing.value?.scope_type, editing.value?.scope_id], () => {
  if (editing.value) loadAlarmCodes()
})

watch(() => editing.value?.rule_type, (t) => {
  if (!t || !editing.value || editing.value.id) return
  Object.keys(paramsLocal).forEach(k => delete paramsLocal[k])
  const defaults = {
    flapping: { window_sec: 600, flip_threshold: 3 },
    storm: { window_sec: 60, count_threshold: 10 },
    maintenance: {},
    silence: {},
    correlation: {},
    rate_limit: { count_threshold: 100 },
  }
  Object.assign(paramsLocal, defaults[t] || {})
})
</script>

<style scoped>
.anr-page {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 12px 0;
  min-height: 0;
  flex: 1;
}

/* 工具栏 */
.anr-toolbar {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-wrap: wrap;
  padding: 0 4px;
}
.anr-filter {
  min-width: 140px;
}
.anr-toolbar-spacer { flex: 1; }

/* 列表 */
.anr-list { flex: 1; min-height: 0; overflow: auto; }
.anr-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}
.anr-table thead th {
  position: sticky;
  top: 0;
  background: var(--surface);
  border-bottom: 1px solid var(--border-light);
  padding: 8px 12px;
  text-align: left;
  font-weight: 600;
  color: var(--text-2);
  font-size: 12px;
  white-space: nowrap;
}
.anr-table tbody td {
  padding: 10px 12px;
  border-bottom: 1px solid var(--border-light);
  color: var(--text);
  vertical-align: middle;
}
.anr-table tbody tr:hover { background: var(--surface-hover); }
.anr-table tbody tr.row-disabled { opacity: 0.55; }
.td-pri { font-variant-numeric: tabular-nums; color: var(--text-3); }
.row-name { font-weight: 500; }
.row-desc { font-size: 12px; color: var(--text-3); margin-top: 2px; }
.td-hit { font-variant-numeric: tabular-nums; text-align: center; }
.td-actions { text-align: right; white-space: nowrap; }
.td-actions .btn-link { padding: 4px 6px; }

/* 类型标签 */
.type-tag {
  display: inline-block;
  padding: 2px 8px;
  font-size: 11px;
  border-radius: 4px;
  font-weight: 500;
}
.type-flapping    { background: #e0e7ff; color: #4338ca; }
.type-storm       { background: #fee2e2; color: #b91c1c; }
.type-maintenance { background: #fef3c7; color: #b45309; }
.type-silence     { background: #f3e8ff; color: #7e22ce; }
.type-correlation { background: #ccfbf1; color: #0f766e; }
.type-rate_limit  { background: #fce7f3; color: #be185d; }

.scope-tag {
  display: inline-block;
  padding: 2px 8px;
  font-size: 11px;
  border-radius: 4px;
  background: var(--surface-2);
  color: var(--text-2);
}
.badge-warn {
  display: inline-block;
  padding: 2px 8px;
  font-size: 11px;
  border-radius: 4px;
  background: #fff7ed;
  color: #c2410c;
}
.badge-mut {
  display: inline-block;
  padding: 2px 8px;
  font-size: 11px;
  border-radius: 4px;
  background: var(--surface-2);
  color: var(--text-3);
}

.toggle-pill {
  border: 1px solid var(--border-light);
  background: var(--surface-2);
  color: var(--text-3);
  padding: 3px 10px;
  font-size: 11px;
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.15s;
}
.toggle-pill.on {
  background: var(--accent-bg);
  border-color: var(--accent);
  color: var(--accent);
}

.anr-empty {
  padding: 48px 24px;
  text-align: center;
  color: var(--text-3);
}
.anr-empty p { margin: 12px 0; }

/* ────── 编辑器抽屉 ────── */
.anr-drawer-mask {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.32);
  display: flex;
  justify-content: flex-end;
  z-index: 1000;
}
.anr-drawer {
  background: var(--surface);
  width: min(680px, 92vw);
  height: 100vh;
  display: flex;
  flex-direction: column;
  box-shadow: -4px 0 16px rgba(0,0,0,0.1);
}
.drawer-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 20px;
  border-bottom: 1px solid var(--border-light);
}
.drawer-head h3 { margin: 0; font-size: 15px; }
.drawer-body {
  flex: 1;
  overflow: auto;
  padding: 16px 20px;
}
.drawer-foot {
  display: flex;
  gap: 8px;
  padding: 12px 20px;
  border-top: 1px solid var(--border-light);
  align-items: center;
}
.drawer-foot .spacer { flex: 1; }

/* 表单 */
.form-section {
  margin-bottom: 20px;
  padding-bottom: 16px;
  border-bottom: 1px dashed var(--border-light);
}
.form-section:last-child { border-bottom: none; }
.form-section-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text);
  margin-bottom: 10px;
}
.form-row {
  margin-bottom: 10px;
}
.form-row-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}
.form-label {
  display: block;
  font-size: 12px;
  color: var(--text-2);
  margin-bottom: 4px;
}
.form-label .required { color: #dc2626; }
.form-input {
  width: 100%;
  padding: 6px 10px;
  border: 1px solid var(--border-light);
  border-radius: 4px;
  background: var(--surface-input, var(--surface));
  color: var(--text);
  font-size: 13px;
  font-family: inherit;
}
.form-input:focus { outline: none; border-color: var(--accent); }
.form-hint { font-size: 11px; color: var(--text-3); margin-top: 4px; line-height: 1.5; }
.hint-warn { color: #b45309; font-weight: 500; }

.radio-group {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.radio-pill {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border: 1px solid var(--border-light);
  border-radius: 14px;
  cursor: pointer;
  font-size: 12px;
}
.radio-pill input { margin: 0; }
.radio-pill:has(input:checked) {
  background: var(--accent-bg);
  border-color: var(--accent);
  color: var(--accent);
}

.check-row {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  font-size: 13px;
  margin-bottom: 8px;
  cursor: pointer;
}
.check-row input { margin-top: 3px; }

/* ────── 告警码多选 (跟 AlarmRuleTemplates 同模式) ────── */
.multi-select {
  position: relative;
  width: 100%;
}
.multi-trigger {
  width: 100%;
  min-height: 32px;
  padding: 4px 28px 4px 8px;
  border: 1px solid var(--border-light);
  border-radius: 4px;
  background: var(--surface);
  cursor: pointer;
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  align-items: center;
  position: relative;
}
.multi-trigger:hover { border-color: var(--accent); }
.multi-trigger.active { border-color: var(--accent); box-shadow: 0 0 0 2px var(--accent-bg); }
.ms-chip {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  padding: 2px 6px;
  background: var(--accent-bg);
  color: var(--accent);
  border-radius: 3px;
  font-size: 11px;
  font-family: var(--font-num, monospace);
}
.ms-x { cursor: pointer; padding: 0 2px; font-weight: bold; }
.ms-x:hover { color: #dc2626; }
.ms-ph { color: var(--text-3); font-size: 12px; padding: 0 2px; }
.ms-caret { position: absolute; right: 8px; top: 50%; transform: translateY(-50%); color: var(--text-3); }
.multi-panel {
  position: absolute;
  top: 100%;
  left: 0;
  right: 0;
  margin-top: 4px;
  max-height: 280px;
  overflow-y: auto;
  background: var(--surface);
  border: 1px solid var(--border-light);
  border-radius: 4px;
  box-shadow: 0 4px 12px rgba(0,0,0,0.08);
  z-index: 100;
  padding: 4px;
}
.multi-search {
  width: 100%;
  padding: 6px 8px;
  margin-bottom: 4px;
  border: 1px solid var(--border-light);
  border-radius: 3px;
  font-size: 12px;
  background: var(--surface);
}
.multi-opt {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 8px;
  cursor: pointer;
  font-size: 12px;
  border-radius: 3px;
}
.multi-opt:hover { background: var(--surface-hover); }
.multi-opt.active { background: var(--accent-bg); }
.ms-check { width: 16px; color: var(--accent); font-weight: bold; }
.ms-code {
  background: var(--surface-2);
  padding: 1px 6px;
  border-radius: 3px;
  font-size: 11px;
  color: var(--text-2);
  font-family: var(--font-num, monospace);
  min-width: 60px;
}
.ms-name { color: var(--text); }
.muted { color: var(--text-3); }
.center { text-align: center; }
.pad { padding: 12px; }
.applicable-note {
  font-size: 11px;
  color: var(--text-3);
  padding: 4px 8px;
  background: var(--surface-2);
  border-radius: 3px;
  margin-bottom: 4px;
}
.trig-tag {
  margin-left: auto;
  padding: 1px 6px;
  font-size: 10px;
  border-radius: 3px;
  font-weight: 500;
  flex-shrink: 0;
}
.trig-tag.trig-event { background: #e0e7ff; color: #4338ca; }
.trig-tag.trig-param { background: #d1fae5; color: #047857; }
.trig-tag.trig-both  { background: #fef3c7; color: #b45309; }

/* ────── 降噪规则说明抽屉 (跟 HealthRules 一致) ────── */
.doc-mask {
  position: fixed; top: 0; left: 0; right: 0; bottom: 0;
  background: rgba(0, 0, 0, 0.35); z-index: 1100;
  display: flex; justify-content: flex-end;
}
.doc-drawer {
  width: min(540px, 100vw);
  height: 100vh;
  background: #fff;
  box-shadow: -4px 0 16px rgba(0, 0, 0, 0.12);
  display: flex; flex-direction: column;
}
.doc-head {
  padding: 16px 20px; border-bottom: 1px solid #e5e7eb;
  display: flex; align-items: center; justify-content: space-between;
}
.doc-head h3 { margin: 0; font-size: 16px; }
.doc-close {
  border: none; background: transparent; cursor: pointer;
  font-size: 22px; line-height: 1; color: #6b7280;
}
.doc-close:hover { color: #111827; }
.doc-body {
  padding: 16px 20px; overflow-y: auto; font-size: 13px; line-height: 1.7;
  flex: 1;
}
.doc-body h4 {
  margin: 20px 0 8px;
  font-size: 14px;
  color: #6366f1;
  border-left: 3px solid #6366f1;
  padding-left: 8px;
}
.doc-body h4:first-of-type { margin-top: 0; }
.doc-body p { margin: 0 0 8px; }
.doc-body ul, .doc-body ol { padding-left: 20px; margin: 0 0 10px; }
.doc-body li { margin-bottom: 4px; }
.doc-intro {
  background: rgba(99, 102, 241, 0.06);
  border-radius: 6px;
  padding: 10px 12px;
  margin: 0 0 16px;
  font-size: 13px;
  line-height: 1.7;
}
.doc-table { width: 100%; border-collapse: collapse; margin: 4px 0 12px; font-size: 12px; }
.doc-table th, .doc-table td { border: 1px solid #e5e7eb; padding: 6px 10px; text-align: left; }
.doc-table th { background: #f9fafb; font-weight: 600; }

/* ────── mini modal ────── */
.anr-mini-mask {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.42);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1001;
}
.anr-mini {
  background: var(--surface);
  border-radius: 8px;
  width: min(480px, 92vw);
  max-height: 80vh;
  display: flex;
  flex-direction: column;
}
.anr-mini.big {
  width: min(880px, 95vw);
}
.mini-body {
  padding: 16px 20px;
  overflow: auto;
  flex: 1;
}
.mini-body code {
  background: var(--surface-2);
  padding: 1px 6px;
  border-radius: 3px;
  font-size: 12px;
}
.mini-body .muted {
  color: var(--text-3);
  font-size: 12px;
}
.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12px;
}
.data-table th, .data-table td {
  padding: 6px 10px;
  text-align: left;
  border-bottom: 1px solid var(--border-light);
}

/* transitions */
.anr-drawer-fade-enter-active, .anr-drawer-fade-leave-active {
  transition: opacity 0.16s;
}
.anr-drawer-fade-enter-from, .anr-drawer-fade-leave-to {
  opacity: 0;
}

/* 共享按钮 */
.btn-primary {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 6px 14px;
  background: var(--accent);
  color: white;
  border: 1px solid var(--accent);
  border-radius: 4px;
  cursor: pointer;
  font-size: 13px;
}
.btn-primary:hover { opacity: 0.88; }
.btn-primary:disabled { opacity: 0.45; cursor: not-allowed; }
.btn-secondary {
  padding: 6px 14px;
  background: var(--surface-2);
  border: 1px solid var(--border-light);
  color: var(--text);
  border-radius: 4px;
  cursor: pointer;
  font-size: 13px;
}
.btn-link {
  background: none;
  border: none;
  color: var(--accent);
  cursor: pointer;
  font-size: 13px;
  padding: 4px;
  display: inline-flex;
  gap: 4px;
  align-items: center;
}
.btn-link:hover { background: var(--surface-hover); border-radius: 4px; }
.btn-link.danger { color: #dc2626; }
.btn-link:disabled { color: var(--text-3); cursor: not-allowed; }
.btn-icon {
  background: none;
  border: none;
  cursor: pointer;
  padding: 4px;
  color: var(--text-3);
}
.btn-icon:hover { color: var(--text); }
</style>
