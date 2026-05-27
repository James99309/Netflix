<template>
  <Teleport to="body">
    <Transition name="drawer-fade">
      <div class="drawer-mask" v-if="visible" @click.self="handleClose"></div>
    </Transition>
    <Transition name="drawer-slide">
      <aside class="drawer-panel" v-if="visible" role="dialog" aria-label="设备详情">
        <header class="drawer-header">
          <div class="drawer-title-wrap">
            <h3 class="drawer-title">{{ device?.name || '设备详情' }}</h3>
            <span v-if="device" class="status-badge" :class="device.status">
              {{ STATUS_LABELS[device.status] || device.status }}
            </span>
          </div>
          <div class="drawer-header-actions">
            <!-- G-026: tab-aware refresh + 状态指示 + "上次更新 X 前" -->
            <span v-if="lastUpdatedLabel" class="refresh-ago" :title="lastUpdatedLabel">{{ lastUpdatedLabel }}</span>
            <button class="btn-icon" :class="`refresh-${refreshState}`"
                    @click="onRefreshCurrent"
                    :disabled="refreshState === 'sending'"
                    aria-label="刷新当前页"
                    :title="refreshTooltip">
              <Loader2 v-if="refreshState === 'sending'" :size="16" class="spinning" />
              <Check v-else-if="refreshState === 'synced'" :size="16" />
              <AlertOctagon v-else-if="refreshState === 'error'" :size="16" />
              <RefreshCw v-else :size="16" />
            </button>
            <button class="btn-icon" @click="handleClose" aria-label="关闭">
              <X :size="18" />
            </button>
          </div>
        </header>

        <div class="drawer-body-wrap">
          <NfTabs v-model="activeTab" :tabs="tabList">
            <!-- ==================== Tab 1: 设备信息 ==================== -->
            <template #device>
              <div class="tab-scroll" v-if="device">
                <section class="detail-section">
                  <h4 class="section-title">基本信息</h4>
                  <dl class="detail-grid">
                    <div class="detail-item">
                      <dt>设备名称</dt>
                      <dd>{{ device.name || '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>设备类型</dt>
                      <dd>{{ device.type || '—' }}</dd>
                    </div>
                    <div class="detail-item" v-if="device.type === '对讲机'">
                      <dt>对讲机 ID</dt>
                      <dd class="mono">{{ device.talkie_id ?? '—' }}</dd>
                    </div>
                    <div class="detail-item" v-if="device.type === '信道机'">
                      <dt>中继器 ID</dt>
                      <dd class="mono">{{ device.repeater_id ?? '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>产品型号</dt>
                      <dd>{{ device.product_model || '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>品牌</dt>
                      <dd>{{ device.product_brand || '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>产品名称</dt>
                      <dd>{{ device.product_name || '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>在线状态</dt>
                      <dd>
                        <span class="status-badge" :class="device.status">
                          {{ STATUS_LABELS[device.status] || device.status }}
                        </span>
                      </dd>
                    </div>
                    <div class="detail-item detail-item-wide">
                      <dt>产品规格</dt>
                      <dd class="pre-line">{{ productTypeInfo?.spec || '—' }}</dd>
                    </div>
                    <div class="detail-item detail-item-wide">
                      <dt>产品描述</dt>
                      <dd class="pre-line">{{ productTypeInfo?.description || '—' }}</dd>
                    </div>
                  </dl>
                </section>

                <section class="detail-section">
                  <h4 class="section-title">
                    位置信息
                    <span class="loc-mode-badge" :class="'mode-' + (device.location_mode || 'indoor')">
                      {{ (device.location_mode || 'indoor') === 'indoor' ? '🏢 室内' : '🌍 室外' }}
                    </span>
                  </h4>
                  <dl class="detail-grid">
                    <div class="detail-item detail-item-wide">
                      <dt>位置描述</dt>
                      <dd>{{ device.location_desc || '—' }}</dd>
                    </div>
                    <!-- 室内字段 -->
                    <template v-if="(device.location_mode || 'indoor') === 'indoor'">
                      <div class="detail-item">
                        <dt>所在区域</dt>
                        <dd>{{ areaName || '—' }}</dd>
                      </div>
                      <div class="detail-item">
                        <dt>所在楼层</dt>
                        <dd>{{ floorName || '—' }}</dd>
                      </div>
                      <div class="detail-item" v-if="device.indoorPos">
                        <dt>室内坐标</dt>
                        <dd class="mono">{{ device.indoorPos[0].toFixed(1) }}m, {{ device.indoorPos[1].toFixed(1) }}m</dd>
                      </div>
                    </template>
                    <!-- 室外字段 -->
                    <template v-else>
                      <div class="detail-item">
                        <dt>经度</dt>
                        <dd class="mono">{{ formatCoord(device.pos?.[0]) }}</dd>
                      </div>
                      <div class="detail-item">
                        <dt>纬度</dt>
                        <dd class="mono">{{ formatCoord(device.pos?.[1]) }}</dd>
                      </div>
                    </template>
                    <div class="detail-item" v-if="device.address">
                      <dt>详细地址</dt>
                      <dd>{{ device.address }}</dd>
                    </div>
                  </dl>
                </section>

                <section class="detail-section" v-if="hasCap('ble_beacon')">
                  <h4 class="section-title">BLE 信标信息</h4>
                  <dl class="detail-grid">
                    <div class="detail-item detail-item-wide">
                      <dt>UUID</dt>
                      <dd class="mono">{{ device.ble_uuid || '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>Major</dt>
                      <dd class="mono">{{ device.major ?? '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>Minor</dt>
                      <dd class="mono">{{ device.minor ?? '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>RSSI @1m (dBm)</dt>
                      <dd class="mono">{{ device.tx_power ?? '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>MAC 地址</dt>
                      <dd class="mono">{{ device.mac_address || '—' }}</dd>
                    </div>
                  </dl>
                </section>

                <section class="detail-section" v-if="hasCap('driver_managed') && hasNetworkInfo">
                  <h4 class="section-title">网络与编码</h4>
                  <dl class="detail-grid">
                    <div class="detail-item" v-if="device.sn">
                      <dt>序列号 (SN)</dt>
                      <dd class="mono">{{ device.sn }}</dd>
                    </div>
                    <div class="detail-item" v-if="device.device_code">
                      <dt>设备编码</dt>
                      <dd class="mono">{{ device.device_code }}</dd>
                    </div>
                    <div class="detail-item" v-if="device.device_ip && device.type !== '天线' && device.type !== '信标'">
                      <dt>IP 地址</dt>
                      <dd class="mono">{{ device.device_ip }}</dd>
                    </div>
                    <div class="detail-item" v-if="device.device_port">
                      <dt>端口</dt>
                      <dd class="mono">{{ device.device_port }}</dd>
                    </div>
                    <div class="detail-item" v-if="device.tag">
                      <dt>标签</dt>
                      <dd>{{ device.tag }}</dd>
                    </div>
                  </dl>
                </section>

                <section class="detail-section" v-if="device.cabinet_no || device.cabinet_sub_no">
                  <h4 class="section-title">充电柜信息</h4>
                  <dl class="detail-grid">
                    <div class="detail-item" v-if="device.cabinet_no">
                      <dt>柜编号</dt>
                      <dd class="mono">{{ device.cabinet_no }}</dd>
                    </div>
                    <div class="detail-item" v-if="device.cabinet_sub_no">
                      <dt>子编号</dt>
                      <dd class="mono">{{ device.cabinet_sub_no }}</dd>
                    </div>
                  </dl>
                </section>

                <section class="detail-section">
                  <h4 class="section-title">其他信息</h4>
                  <dl class="detail-grid">
                    <div class="detail-item" v-if="systemName">
                      <dt>所属系统</dt>
                      <dd>{{ systemName }}</dd>
                    </div>
                    <div class="detail-item" v-if="gatewayName">
                      <dt>所属网关</dt>
                      <dd>{{ gatewayName }}</dd>
                    </div>
                    <div class="detail-item" v-if="device.active_time">
                      <dt>激活时间</dt>
                      <dd>{{ formatTimestamp(device.active_time) }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>最后活动</dt>
                      <dd>{{ device.last_seen_at ? formatISO(device.last_seen_at) : '从未上报' }}</dd>
                    </div>
                  </dl>
                </section>
              </div>
            </template>

            <!-- ==================== Tab 2: 驱动基本信息 ==================== -->
            <template #driver>
              <div class="tab-scroll">
                <!-- 顶部状态条: active_target 状态非 running 时提醒 -->
                <div v-if="driverInfo?.active_target?.status === 'stopped'"
                     class="dict-banner warning">
                  ⚠️ 驱动已停止，参数值可能未实时更新
                </div>
                <div v-else-if="driverInfo?.active_target?.status === 'failed'"
                     class="dict-banner error">
                  ⚠️ 驱动启动失败：{{ driverInfo?.active_target?.last_error || '原因未知' }}
                </div>
                <div v-else-if="driverInfo?.dict_source === 'fallback_product_type'"
                     class="dict-banner info">
                  ℹ️ 字典来自产品库手动绑定，未匹配到该网关的激活驱动
                </div>

                <div class="empty-inline" v-if="!driverInfo?.driver">
                  <p v-if="loading">加载中…</p>
                  <p v-else-if="driverInfo?.dict_source_reason === 'device_no_gateway'">
                    设备未绑定网关，请先在设备管理中分配网关
                  </p>
                  <p v-else-if="driverInfo?.dict_source_reason === 'no_product_type'">
                    设备未设置产品类型
                  </p>
                  <p v-else-if="driverInfo?.dict_source_reason === 'no_active_target'">
                    该网关未激活「{{ driverInfo?.matched_model || device?.product_model || '?' }}」类型的驱动
                  </p>
                  <p v-else-if="driverInfo?.dict_source_reason === 'not_driver_managed'">
                    该设备通过手动方式管理，无驱动字典
                  </p>
                  <p v-else>未匹配到驱动。设备型号「{{ driverInfo?.matched_model || device?.product_model || '未知' }}」未在任何驱动的支持机型列表中。</p>
                </div>
                <section v-else class="detail-section">
                  <dl class="detail-grid">
                    <div class="detail-item">
                      <dt>驱动名称</dt>
                      <dd>{{ driverInfo.driver.xml_name || driverInfo.driver.name }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>驱动代号 (code)</dt>
                      <dd class="mono">{{ driverInfo.driver.xml_code || '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>UniqueKey</dt>
                      <dd class="mono">{{ driverInfo.driver.unique_key || '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>版本</dt>
                      <dd class="mono">{{ driverInfo.driver.driver_version || driverInfo.driver.version }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>驱动类型</dt>
                      <dd class="mono">{{ driverInfo.driver.drive_type || '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>端口</dt>
                      <dd class="mono">{{ driverInfo.driver.xml_port || driverInfo.driver.spring_port || '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>Spring Port</dt>
                      <dd class="mono">{{ driverInfo.driver.spring_port || '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>Application Name</dt>
                      <dd class="mono">{{ driverInfo.driver.application_name || '—' }}</dd>
                    </div>
                    <div class="detail-item detail-item-wide">
                      <dt>描述</dt>
                      <dd>{{ driverInfo.driver.xml_description || driverInfo.driver.description || '—' }}</dd>
                    </div>
                    <div class="detail-item detail-item-wide">
                      <dt>支持机型</dt>
                      <dd>
                        <span v-for="m in driverInfo.driver.device_models" :key="m" class="model-chip">{{ m }}</span>
                        <span v-if="!driverInfo.driver.device_models?.length">—</span>
                      </dd>
                    </div>
                  </dl>
                </section>
              </div>
            </template>

            <!-- ==================== Tab 3: 设备参数 ==================== -->
            <template #params>
              <div class="tab-scroll">
                <!-- 顶部状态条复用驱动 tab 的状态提示 -->
                <div v-if="driverInfo?.active_target?.status === 'stopped'"
                     class="dict-banner warning">
                  ⚠️ 驱动已停止，参数值可能未实时更新
                </div>
                <div v-else-if="driverInfo?.active_target?.status === 'failed'"
                     class="dict-banner error">
                  ⚠️ 驱动启动失败
                </div>

                <div class="empty-inline" v-if="!driverInfo?.params?.length">
                  <p v-if="loading">加载中…</p>
                  <p v-else-if="driverInfo?.dict_source_reason === 'no_active_target'">
                    该网关未激活对应驱动，无参数字典
                  </p>
                  <p v-else-if="driverInfo?.dict_source_reason === 'device_no_gateway'">
                    设备未绑定网关
                  </p>
                  <p v-else-if="driverInfo?.dict_source_reason === 'not_driver_managed'">
                    该设备通过手动方式管理，无参数字典
                  </p>
                  <p v-else>无参数定义（未匹配到驱动或该驱动未定义参数）</p>
                </div>
                <!-- G-019.5: 按 data_class 分块 (telemetry → config → 其他); 空 group 不渲染 -->
                <!-- G-026: RW 参数按 valType 切控件 (开关 / 数字 / 文本), 状态机指示下发进度 -->
                <template v-else>
                  <section v-for="g in paramGroups" :key="g.key" class="param-group">
                    <h4 class="param-group-title">
                      <span class="param-group-icon">{{ g.icon }}</span>
                      {{ g.label }}
                      <span class="param-group-count">({{ g.items.length }})</span>
                    </h4>
                    <div class="param-table">
                      <div class="param-head">
                        <span>参数名</span>
                        <span>参数码</span>
                        <span>当前值</span>
                        <span>单位</span>
                        <span style="text-align:right">状态</span>
                      </div>
                      <div v-for="p in g.items" :key="p.param_code" class="param-row">
                        <div class="param-cell name">{{ p.param_name || '—' }}</div>
                        <div class="param-cell mono code">{{ p.param_code }}</div>
                        <div class="param-cell value" :title="p.value_updated_at ? `更新于 ${formatISO(p.value_updated_at)}` : '未上报'">
                          <!-- RW: 按 valType 切控件 -->
                          <template v-if="p.power_rw === 'RW' && !readonly">
                            <!-- valType=2 开关 (0/1) -->
                            <label v-if="p.val_type === '2'" class="param-switch">
                              <input type="checkbox"
                                     :checked="String(getEditValue(p)) === '1'"
                                     :disabled="isLocked(p.param_code)"
                                     @change="commitToggle(p, $event)" />
                              <span class="param-switch-track"><span class="param-switch-thumb"></span></span>
                              <span class="param-switch-label">{{ String(getEditValue(p)) === '1' ? '开' : '关' }}</span>
                            </label>
                            <!-- valType=1 数字 (整数, step=1) / valType=4 文本输入 -->
                            <input v-else-if="p.val_type === '1' || p.val_type === '4'"
                                   :type="p.val_type === '1' ? 'number' : 'text'"
                                   class="param-input"
                                   :value="getEditValue(p) ?? ''"
                                   :min="parseValScope(p.val_scope)?.min"
                                   :max="parseValScope(p.val_scope)?.max"
                                   :step="p.val_type === '1' ? '1' : undefined"
                                   :disabled="isLocked(p.param_code)"
                                   :title="rangeHint(p)"
                                   :placeholder="rangeHint(p)"
                                   @keydown.enter="commitFromInput(p, $event)"
                                   @blur="commitFromInput(p, $event)" />
                            <!-- valType=3 下拉 (当前驱动未用; 退化文本) / 其他/缺失 valType -->
                            <input v-else
                                   type="text"
                                   class="param-input"
                                   :value="getEditValue(p) ?? ''"
                                   :disabled="isLocked(p.param_code)"
                                   @keydown.enter="commitFromInput(p, $event)"
                                   @blur="commitFromInput(p, $event)" />
                          </template>
                          <!-- R-only: 直接展示 -->
                          <template v-else>
                            <span v-if="p.current_value != null" class="mono value-has">{{ p.current_value }}</span>
                            <span v-else class="value-none">—</span>
                          </template>
                        </div>
                        <div class="param-cell unit">{{ p.unit || '—' }}</div>
                        <div class="param-cell rw">
                          <span class="param-status" :class="`status-${statusOf(p.param_code)}`" :title="statusTitleOf(p.param_code)">
                            <Loader2 v-if="statusOf(p.param_code) === 'sending'" :size="13" class="spinning" />
                            <Clock v-else-if="statusOf(p.param_code) === 'confirming'" :size="13" />
                            <Check v-else-if="statusOf(p.param_code) === 'synced'" :size="13" />
                            <AlertTriangle v-else-if="statusOf(p.param_code) === 'timeout'" :size="13" />
                            <AlertOctagon v-else-if="statusOf(p.param_code) === 'error'" :size="13" />
                            <span v-else class="rw-badge" :class="p.power_rw === 'RW' ? 'writable' : 'readonly'">
                              {{ p.power_rw || 'R' }}
                            </span>
                            <span v-if="statusOf(p.param_code) !== 'idle'" class="param-status-text">
                              {{ statusLabelOf(p.param_code) }}
                            </span>
                          </span>
                        </div>
                      </div>
                    </div>
                  </section>
                </template>
              </div>
            </template>

            <!-- ==================== Tab 4: 告警 v2 (2026-05-24 重设计, v2 修订版) ==================== -->
            <template #alarms>
              <div class="tab-scroll alarm-tab-v2">
                <section class="detail-section">
                  <h4 class="section-title">告警项 ({{ sortedAlarmCodes.length }})</h4>

                  <div class="empty-inline" v-if="loading">
                    <p>加载中…</p>
                  </div>
                  <div class="empty-inline" v-else-if="!sortedAlarmCodes.length">
                    <p>该设备所属驱动未定义告警类型</p>
                  </div>

                  <div v-else class="alarm-row-list">
                    <div v-for="c in sortedAlarmCodes" :key="c.code" class="alarm-row-v2">
                      <div class="alarm-row-head"
                           :class="'alarm-row-' + c.current_status"
                           @click="toggleExpanded(c.code)">
                        <span class="alarm-dot"
                              :class="isActiveStatus(c.current_status) ? 'dot-red' : 'dot-green'"></span>
                        <span class="alarm-row-name">{{ alarmCodeName(c) }}</span>
                        <span v-if="c.level" :class="['level-chip', 'level-' + c.level]">
                          {{ levelLabelV2(c.level) }}
                        </span>
                        <!-- DDP-S2: 字典外野告警标识 (admin 模式才会出现 is_in_dict=false) -->
                        <span v-if="c.is_in_dict === false" class="dict-out-chip" title="该告警码不在驱动字典也不在全局字典, 字典维护人员请补字典">字典外</span>
                        <span class="alarm-status-label"
                              :class="isActiveStatus(c.current_status) ? 'label-red' : 'label-gray'">
                          {{ statusLabelV2(c.current_status) }}
                        </span>
                        <span class="alarm-row-code">{{ c.code }}</span>
                        <span class="alarm-row-spacer"></span>
                        <span class="ar-caret">{{ expandedCodes.has(c.code) ? '▼' : '▶' }}</span>
                      </div>

                      <div v-if="expandedCodes.has(c.code)" class="alarm-row-body">
                        <!-- 未触发 / 已恢复 - 仅显示当前状态 + (可选) 驱动定义 -->
                        <template v-if="!isActiveStatus(c.current_status)">
                          <div class="alarm-info-block alarm-info-block-quiet">
                            <div class="alarm-info-cell alarm-info-cell-inline">
                              <span class="alarm-info-label">当前状态</span>
                              <span class="alarm-info-value">{{ statusLabelV2(c.current_status) }}</span>
                            </div>
                            <div class="alarm-info-cell alarm-info-cell-inline" v-if="c.description">
                              <span class="alarm-info-label">驱动定义</span>
                              <span class="alarm-info-value alarm-desc">{{ c.description }}</span>
                            </div>
                          </div>
                        </template>

                        <!-- 触发中 - 当前事件信息块 (含事件ID + 两按钮) -->
                        <template v-else>
                          <div class="alarm-info-block">
                            <div class="alarm-info-grid-2col">
                              <div class="alarm-info-cell">
                                <span class="alarm-info-label">当前状态</span>
                                <span class="alarm-info-value status-active">{{ statusLabelV2(c.current_status) }}</span>
                              </div>
                              <div class="alarm-info-cell">
                                <span class="alarm-info-label">触发时间</span>
                                <span class="alarm-info-value mono">{{ formatDateTime(c.first_occurred) }}</span>
                              </div>
                              <div class="alarm-info-cell">
                                <span class="alarm-info-label">持续时间</span>
                                <span class="alarm-info-value">{{ _formatMs(Date.now() - new Date(c.first_occurred).getTime()) }}</span>
                              </div>
                              <div class="alarm-info-cell">
                                <span class="alarm-info-label">累计触发次数</span>
                                <span class="alarm-info-value"><b>{{ c.total_times }}</b> 次</span>
                              </div>
                            </div>
                            <div class="alarm-event-row" v-if="c.current_alarm_id">
                              <span class="alarm-info-label">当前事件</span>
                              <span class="alarm-event-id">#{{ c.current_alarm_id }}</span>
                              <button class="alarm-icon-btn"
                                      @click.stop="toggleTimeline(c.current_alarm_id)"
                                      :title="expandedTimelines.has(c.current_alarm_id) ? '收起流程时间线' : '查看流程时间线'">
                                <FileClock :size="13" />
                              </button>
                              <button class="alarm-icon-btn"
                                      @click.stop="goAlarmDetail(c.current_alarm_id)"
                                      title="打开告警详情">
                                <ExternalLink :size="13" />
                              </button>
                            </div>
                          </div>

                          <!-- 活跃面板下方的行内时间线 (针对 current_alarm_id) -->
                          <div class="alarm-timeline"
                               v-if="c.current_alarm_id && expandedTimelines.has(c.current_alarm_id)">
                            <div class="alarm-timeline-title">流程时间线</div>
                            <div class="alarm-timeline-list">
                              <div v-for="n in flowTimelineNodes(activeInstance(c))"
                                   :key="n.key"
                                   class="alarm-timeline-node"
                                   :class="[n.done ? 'node-done' : 'node-pending', `node-${n.color}`]">
                                <span class="node-dot"></span>
                                <div class="node-content">
                                  <div class="node-head">
                                    <span class="node-label">{{ n.label }}</span>
                                    <span class="node-time">{{ n.at ? formatDateTime(n.at) : '—' }}</span>
                                  </div>
                                  <div class="node-extra" v-if="n.extra">{{ n.extra }}</div>
                                </div>
                              </div>
                            </div>
                          </div>
                        </template>

                        <!-- 最近告警记录表 (活跃 + 正常都显示, 正常态可能为空) -->
                        <div class="alarm-hist-block">
                          <div class="hist-header">
                            <span class="hist-title">最近告警记录</span>
                            <div class="hist-range">
                              <button v-for="r in HIST_RANGES_V2" :key="r.key"
                                      class="hist-range-btn"
                                      :class="{ active: rangeOfCode(c.code) === r.key }"
                                      @click.stop="setRangeForCode(c.code, r.key)">
                                {{ r.label }}
                              </button>
                            </div>
                          </div>
                          <div class="hist-tbl-wrap">
                            <table class="hist-tbl">
                              <colgroup>
                                <col style="width: 64px" />
                                <col />
                                <col style="width: 64px" />
                                <col style="width: 72px" />
                                <col style="width: 72px" />
                              </colgroup>
                              <thead>
                                <tr>
                                  <th>事件ID</th>
                                  <th>触发时间</th>
                                  <th>持续</th>
                                  <th>流程</th>
                                  <th class="th-actions">操作</th>
                                </tr>
                              </thead>
                              <tbody>
                                <template v-for="(inst, i) in filteredInstances(c, rangeOfCode(c.code))"
                                          :key="inst.alarm_id || i">
                                  <tr :class="isActiveStatus(inst.status) ? 'row-ongoing' : ''">
                                    <td><span class="alarm-event-id">#{{ inst.alarm_id }}</span></td>
                                    <td class="mono">{{ formatDateTime(inst.start) }}</td>
                                    <td>{{ _formatMs(instanceDurationMs(inst)) }}</td>
                                    <td>
                                      <span class="status-pill" :class="'pill-v2-' + inst.status">
                                        {{ statusLabelV2(inst.status) }}
                                      </span>
                                    </td>
                                    <td class="td-actions">
                                      <button class="alarm-icon-btn"
                                              @click.stop="toggleTimeline(inst.alarm_id)"
                                              title="流程时间线">
                                        <FileClock :size="11" />
                                      </button>
                                      <button class="alarm-icon-btn"
                                              @click.stop="goAlarmDetail(inst.alarm_id)"
                                              title="告警详情">
                                        <ExternalLink :size="11" />
                                      </button>
                                    </td>
                                  </tr>
                                  <tr v-if="expandedTimelines.has(inst.alarm_id)" class="alarm-timeline-row">
                                    <td :colspan="5">
                                      <div class="alarm-timeline alarm-timeline-inline">
                                        <div class="alarm-timeline-title">流程时间线</div>
                                        <div class="alarm-timeline-list">
                                          <div v-for="n in flowTimelineNodes(inst)"
                                               :key="n.key"
                                               class="alarm-timeline-node"
                                               :class="[n.done ? 'node-done' : 'node-pending', `node-${n.color}`]">
                                            <span class="node-dot"></span>
                                            <div class="node-content">
                                              <div class="node-head">
                                                <span class="node-label">{{ n.label }}</span>
                                                <span class="node-time">{{ n.at ? formatDateTime(n.at) : '—' }}</span>
                                              </div>
                                              <div class="node-extra" v-if="n.extra">{{ n.extra }}</div>
                                            </div>
                                          </div>
                                        </div>
                                      </div>
                                    </td>
                                  </tr>
                                </template>
                                <tr v-if="!filteredInstances(c, rangeOfCode(c.code)).length">
                                  <td colspan="5" class="hist-empty">
                                    该告警项在{{ HIST_RANGES_V2.find(r => r.key === rangeOfCode(c.code))?.label }}内无记录
                                  </td>
                                </tr>
                              </tbody>
                            </table>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </section>
              </div>
            </template>
          </NfTabs>
        </div>

        <footer class="drawer-footer">
          <button class="btn-secondary" @click="handleClose">关闭</button>
          <button class="btn-primary" @click="handleEdit" v-if="device && !readonly">
            <Edit2 :size="14" />
            编辑信息
          </button>
        </footer>
      </aside>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, computed, watch, onBeforeUnmount, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { X, Edit2, RefreshCw, Loader2, Clock, Check, AlertTriangle, AlertOctagon, FileClock, ExternalLink } from 'lucide-vue-next'
import { api } from '../api'
import NfTabs from './NfTabs.vue'

const router = useRouter()

const STATUS_LABELS = { online: '在线', offline: '离线', alert: '告警' }
const ALARM_HIST_STATUS = { pending: '待处理', processing: '处理中', handled: '已处理' }
// G-031.2: 默认"全部", 管理员视角看完整时序
const ALARM_RANGES = [
  { key: '1h', label: '1 小时', seconds: 3600 },
  { key: '24h', label: '24 小时', seconds: 86400 },
  { key: '7d', label: '7 天', seconds: 604800 },
  { key: 'all', label: '全部', seconds: null },
]
const CURRENT_STATUS_LABELS = {
  pending: '⚠ 激活',
  processing: '⚠ 处理中',
  recovered: '✓ 已恢复',
  never: '● 从未触发',
}

// === 告警 tab v2 (2026-05-24): 状态词汇 + 行内时间窗 ===
const ALARM_CODE_STATUS_LABELS = {
  triggered:    '触发中',
  acknowledged: '已确认',
  processing:   '处理中',
  recovered:    '已恢复',
  never:        '未触发',
}
const HIST_RANGES_V2 = [
  { key: '7d',  label: '近 7d',  hours: 24 * 7 },
  { key: '30d', label: '近 30d', hours: 24 * 30 },
]
const _ALARM_STATUS_RANK_V2 = { triggered: 0, acknowledged: 1, processing: 2, recovered: 3, never: 4 }

const props = defineProps({
  visible: { type: Boolean, default: false },
  device: { type: Object, default: null },
  areas: { type: Array, default: () => [] },
  systems: { type: Array, default: () => [] },
  gateways: { type: Array, default: () => [] },  // Sprint 0 R2
  productTypes: { type: Array, default: () => [] },
  readonly: { type: Boolean, default: false },  // S2-1: 设备中心列表只读模式
  // DDP-S2 (2026-05-27): view_mode 透传给 alarm-summary endpoint
  // 'user' (默认, 前台 DeviceCenterList) 字典锚 + 过滤 suppressed/affects_health
  // 'admin' (系统管理 Devices.vue) 显示所有告警含字典外, 字典外项 UI 加"字典外"标识
  viewMode: { type: String, default: 'user' },
})

// 当前设备绑定的产品型号 (用于派生规格/描述)
const productTypeInfo = computed(() => {
  if (!props.device || !props.device.product_type_id) return null
  return (props.productTypes || []).find(p => p.id === props.device.product_type_id) || null
})

const emit = defineEmits(['update:visible', 'edit', 'refresh-device'])

const activeTab = ref('device')
const driverInfo = ref(null)       // { driver, params, alarms, matched_model }
// G-031.2: alarmSummary 取代 alarmHistory + currentAlarms
const alarmSummary = ref(null)  // { device_id, since, now, stats, codes[] }
const expandedCodes = ref(new Set())
const alarmRange = ref('all')

// === 告警 tab v2 helper (2026-05-24) ===
// 每行独立的时间窗 state (Map<code, range_key>)
const perRowRange = ref(new Map())
function rangeOfCode(code) { return perRowRange.value.get(code) || '7d' }
function setRangeForCode(code, key) {
  const m = new Map(perRowRange.value)
  m.set(code, key)
  perRowRange.value = m
}

function alarmCodeName(c) {
  return c.name || `未命名告警 #${c.code}`
}

// v2 (2026-05-24 修订): 状态判断 + 中文化标签
function isActiveStatus(s) {
  return s === 'triggered' || s === 'acknowledged' || s === 'processing'
}
function levelLabelV2(lv) {
  return { critical: '严重', high: '高', medium: '中', low: '低' }[lv] || lv
}

function statusLabelV2(s) {
  return {
    triggered: '触发中',
    acknowledged: '已确认',
    processing: '处理中',
    recovered: '已恢复',
    resolved: '已解决',
    closed: '已关闭',
    ignored: '已忽略',
    never: '正常',
  }[s] || s
}

// v2: 行内时间线展开状态 (per alarm_id)
const expandedTimelines = ref(new Set())
function toggleTimeline(alarmId) {
  if (!alarmId) return
  const s = new Set(expandedTimelines.value)
  if (s.has(alarmId)) s.delete(alarmId)
  else s.add(alarmId)
  expandedTimelines.value = s
}
function goAlarmDetail(alarmId) {
  if (!alarmId) return
  router.push(`/alarm-center/detail/${alarmId}`)
}

// v2: 时间线节点 helper - 按 Alarm 5 态状态机字段映射
function flowTimelineNodes(inst) {
  if (!inst) return []
  const nodes = []
  // 1) 触发
  nodes.push({
    key: 'triggered',
    label: '触发',
    at: inst.start,
    extra: `累计 ${inst.alarm_times || 1} 次`,
    done: true,
    color: 'red',
  })
  // 2) 已确认 / 处理中
  if (inst.handled_at) {
    const isProcessing = inst.status === 'processing'
    nodes.push({
      key: isProcessing ? 'processing' : 'acknowledged',
      label: isProcessing ? '处理中' : '已确认',
      at: inst.handled_at,
      extra: inst.handled_by_name ? `by ${inst.handled_by_name}` : '',
      done: true,
      color: 'orange',
    })
  } else {
    nodes.push({
      key: 'acknowledged', label: '已确认', at: null,
      extra: '(待操作)', done: false, color: 'gray',
    })
  }
  // 3) 设备恢复
  if (inst.recovered_at) {
    nodes.push({
      key: 'recovered',
      label: '设备恢复',
      at: inst.recovered_at,
      extra: inst.recovery_source ? `源: ${inst.recovery_source}` : '',
      done: true,
      color: 'green',
    })
  } else {
    nodes.push({
      key: 'recovered', label: '设备恢复', at: null,
      extra: '', done: false, color: 'gray',
    })
  }
  // 4) 已忽略 (特殊路径) 或 已关闭
  if (inst.status === 'ignored') {
    nodes.push({
      key: 'ignored',
      label: '已忽略',
      at: inst.updated_at,
      extra: inst.ignore_reason || '',
      done: true,
      color: 'gray',
    })
  } else if (inst.closed_at) {
    nodes.push({
      key: 'closed',
      label: '已关闭',
      at: inst.closed_at,
      extra: inst.closed_by_name ? `by ${inst.closed_by_name}` : (inst.handle_note || ''),
      done: true,
      color: 'gray',
    })
  } else {
    nodes.push({
      key: 'closed', label: '已关闭', at: null,
      extra: '', done: false, color: 'gray',
    })
  }
  return nodes
}

function activeInstance(c) {
  if (!c || !c.instances) return null
  return c.instances.find(i => i.alarm_id === c.current_alarm_id) || c.instances[0] || null
}

function formatDateTime(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  if (isNaN(d.getTime())) return '—'
  const pad = n => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

function instanceDurationMs(inst) {
  if (!inst || !inst.start) return 0
  const start = new Date(inst.start).getTime()
  const endIso = inst.recovered_at || inst.closed_at
  const end = endIso ? new Date(endIso).getTime() : Date.now()
  return end - start
}

const sortedAlarmCodes = computed(() => {
  const arr = (alarmSummary.value?.codes || []).slice()
  arr.sort((a, b) => {
    const ra = _ALARM_STATUS_RANK_V2[a.current_status] ?? 9
    const rb = _ALARM_STATUS_RANK_V2[b.current_status] ?? 9
    if (ra !== rb) return ra - rb
    const ta = a.last_seen ? new Date(a.last_seen).getTime() : 0
    const tb = b.last_seen ? new Date(b.last_seen).getTime() : 0
    return tb - ta
  })
  return arr
})

function filteredInstances(c, rangeKey) {
  const insts = c.instances || []
  const range = HIST_RANGES_V2.find(r => r.key === rangeKey)
  if (!range || range.hours == null) return insts
  const since = Date.now() - range.hours * 3600 * 1000
  return insts.filter(inst => {
    const refIso = inst.recovered_at || inst.closed_at || inst.start
    const ref = new Date(refIso).getTime()
    return ref >= since
  })
}

function _formatMs(ms) {
  if (!ms || ms < 0) return '—'
  const sec = Math.floor(ms / 1000)
  if (sec < 60) return `${sec}s`
  const min = Math.floor(sec / 60)
  if (min < 60) return `${min}m`
  const hr = Math.floor(min / 60)
  if (hr < 24) return `${hr}h ${min % 60}m`
  const day = Math.floor(hr / 24)
  return `${day}d ${hr % 24}h`
}
const loading = computed(() => refreshState.value === 'sending')  // G-026: 派生自 refreshState, 兼容 tab 模板 v-if="loading"

const activeAlarmCount = computed(() => {
  return alarmSummary.value?.stats?.active || 0
})

// G-019.5: 按 data_class 分块参数 (顺序: telemetry → config → 其他兜底)
// 老驱动字典无 data_class → 全部归"其他"块; 不显示空组
const paramGroups = computed(() => {
  const params = driverInfo.value?.params || []
  const groups = [
    { key: 'telemetry', label: '实时遥测', icon: '📈', items: [] },
    { key: 'config',    label: '配置参数', icon: '⚙️',  items: [] },
    { key: 'other',     label: '其他参数', icon: '📋', items: [] },
  ]
  for (const p of params) {
    const cls = p.data_class
    if (cls === 'telemetry') groups[0].items.push(p)
    else if (cls === 'config') groups[1].items.push(p)
    else groups[2].items.push(p)  // status / null / 未识别 全归"其他"
  }
  return groups.filter(g => g.items.length > 0)
})

// 设备能力快查 (派生 productTypeInfo.capabilities)
function hasCap(code) {
  const caps = productTypeInfo.value?.capabilities
  return Array.isArray(caps) && caps.includes(code)
}

const tabList = computed(() => {
  const tabs = [{ key: 'device', label: '设备信息' }]
  if (hasCap('remote_control')) {
    tabs.push({ key: 'driver', label: '驱动基本信息' })
    tabs.push({ key: 'params', label: '设备参数', badge: driverInfo.value?.params?.length || '' })
  }
  if (hasCap('alarm_report')) {
    tabs.push({ key: 'alarms', label: '告警', badge: activeAlarmCount.value || '' })
  }
  return tabs
})

// 当前激活 tab 被隐藏 (能力变化或切设备) -> 自动回退到 device
watch(tabList, (newTabs) => {
  if (!newTabs.find(t => t.key === activeTab.value)) {
    activeTab.value = 'device'
  }
})

const areaName = computed(() => {
  // I2: 先用 area_id, 否则通过 floor_id 反推
  if (props.device?.area_id) {
    return props.areas.find(a => a.id === props.device.area_id)?.name || ''
  }
  if (props.device?.floor_id) {
    for (const a of (props.areas || [])) {
      if ((a.floors || []).some(x => x.id === props.device.floor_id)) return a.name
    }
  }
  return ''
})
const floorName = computed(() => {
  // I2: 不短路依赖 area_id——历史数据只有 floor_id 时遍历找
  if (!props.device?.floor_id) return ''
  for (const a of (props.areas || [])) {
    const f = (a.floors || []).find(x => x.id === props.device.floor_id)
    if (f) return f.name
  }
  return ''
})
const systemName = computed(() => {
  if (!props.device?.system_id) return ''
  return props.systems.find(s => s.id === props.device.system_id)?.name || ''
})
const gatewayName = computed(() => {  // Sprint 0 R2
  if (!props.device?.gateway_id) return ''
  return props.gateways.find(g => g.id === props.device.gateway_id)?.name || ''
})
const hasNetworkInfo = computed(() => {
  const d = props.device
  if (!d) return false
  return d.sn || d.device_code || d.device_ip || d.device_port || d.tag
})

// G-031.2: 时段标签 + 时序轴范围 + 各种 helper
const alarmRangeLabel = computed(() => {
  const r = ALARM_RANGES.find(x => x.key === alarmRange.value)
  return r ? r.label : '全部'
})
function currentStatusLabel(s) { return CURRENT_STATUS_LABELS[s] || s || '—' }

// 时序范围: rangeStart = now - seconds, rangeEnd = now;
// "全部"时 rangeStart 取所有 instance 的最早 first_occurred, 没有就回退 7 天
const timelineRange = computed(() => {
  const nowMs = alarmSummary.value?.now ? new Date(alarmSummary.value.now).getTime() : Date.now()
  const r = ALARM_RANGES.find(x => x.key === alarmRange.value)
  if (r && r.seconds) return { start: nowMs - r.seconds * 1000, end: nowMs }
  // 全部 — 找最早 instance
  let earliest = nowMs
  for (const c of alarmSummary.value?.codes || []) {
    if (c.first_occurred) {
      const t = new Date(c.first_occurred).getTime()
      if (t < earliest) earliest = t
    }
  }
  if (earliest >= nowMs) earliest = nowMs - 7 * 24 * 3600 * 1000
  // 留 5% 头部余量, 防止首点贴边
  const pad = (nowMs - earliest) * 0.05
  return { start: earliest - pad, end: nowMs }
})

function timelinePct(iso) {
  if (!iso) return 0
  const { start, end } = timelineRange.value
  const t = new Date(iso).getTime()
  const span = Math.max(end - start, 1)
  const p = ((t - start) / span) * 100
  return Math.max(0, Math.min(100, p))
}
function timelineBarStyle(inst) {
  const { end } = timelineRange.value
  const startP = timelinePct(inst.start)
  const endP = inst.end ? timelinePct(inst.end) : timelinePct(new Date(end).toISOString())
  const width = Math.max(endP - startP, 0.5)  // 至少 0.5% 宽防止看不到
  return { left: startP + '%', width: width + '%' }
}
const timelineAxisStart = computed(() => formatAxisDate(timelineRange.value.start))
const timelineAxisMid = computed(() => formatAxisDate((timelineRange.value.start + timelineRange.value.end) / 2))
function formatAxisDate(ms) {
  const d = new Date(ms)
  if (isNaN(d.getTime())) return '—'
  return `${d.getMonth() + 1}/${d.getDate()}`
}
function formatRelativeShort(iso) {
  if (!iso) return '—'
  const t = new Date(iso).getTime()
  const diff = Date.now() - t
  if (diff < 60_000) return '刚刚'
  if (diff < 3600_000) return Math.floor(diff / 60_000) + ' 分钟前'
  if (diff < 86400_000) return Math.floor(diff / 3600_000) + ' 小时前'
  return Math.floor(diff / 86400_000) + ' 天前'
}
function formatDuration(startIso, endIso) {
  if (!startIso) return '—'
  const s = new Date(startIso).getTime()
  const e = endIso ? new Date(endIso).getTime() : Date.now()
  const diff = e - s
  if (diff < 60_000) return Math.floor(diff / 1000) + ' 秒'
  if (diff < 3600_000) return Math.floor(diff / 60_000) + ' 分钟'
  if (diff < 86400_000) return Math.floor(diff / 3600_000) + ' 小时'
  const days = Math.floor(diff / 86400_000)
  const hours = Math.floor((diff % 86400_000) / 3600_000)
  return `${days}d ${hours}h`
}
function toggleExpanded(code) {
  const s = new Set(expandedCodes.value)
  if (s.has(code)) s.delete(code); else s.add(code)
  expandedCodes.value = s
}

function formatCoord(v) {
  if (v == null || v === '') return '—'
  const n = Number(v)
  return Number.isFinite(n) ? n.toFixed(6) : '—'
}
function formatTimestamp(sec) {
  if (!sec) return '—'
  const d = new Date(Number(sec) * 1000)
  if (isNaN(d.getTime())) return '—'
  return d.toLocaleString('zh-CN', { hour12: false })
}
function formatISO(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  if (isNaN(d.getTime())) return iso
  return d.toLocaleString('zh-CN', { hour12: false })
}

// G-026: 拆分刷新 — 按 tab 分别刷, refreshAll 仅用于抽屉打开 / 切设备 (并行 driver+alarms)
// 'device' tab 数据来自父 props.device, 通过 emit('refresh-device') 让 Devices.vue 重拉.
const refreshState = ref('idle')   // 'idle' | 'sending' | 'synced' | 'error'
const refreshMsg = ref('')
const lastUpdated = ref({})        // { device, driver, params, alarms } -> Date.now() ms
const now = ref(Date.now())        // 每 10s 跳一次, 让"X 秒前"重新渲染
let _nowTimer = null

function _ok(scope) {
  lastUpdated.value = { ...lastUpdated.value, [scope]: Date.now() }
  refreshState.value = 'synced'
  refreshMsg.value = ''
  setTimeout(() => { if (refreshState.value === 'synced') refreshState.value = 'idle' }, 1500)
}
function _fail(msg) {
  refreshState.value = 'error'
  refreshMsg.value = msg
  setTimeout(() => { if (refreshState.value === 'error') refreshState.value = 'idle' }, 3500)
}

async function _fetchDriverInfo() {
  const di = await api.get(`/api/devices/${props.device.id}/driver-info`)
  driverInfo.value = di
  const t = Date.now()
  lastUpdated.value = { ...lastUpdated.value, driver: t, params: t }
}
// G-031.2: 改调一次 /api/devices/<id>/alarm-summary 拿结构化数据
// DDP-S2 (2026-05-27): 透传 view_mode 给后端 facade
async function _fetchAlarms() {
  const r = ALARM_RANGES.find(x => x.key === alarmRange.value) || ALARM_RANGES[0]
  const since = r.seconds ? new Date(Date.now() - r.seconds * 1000).toISOString() : null
  const qs = new URLSearchParams()
  if (since) qs.append('since', since)
  qs.append('view_mode', props.viewMode || 'user')
  const url = `/api/devices/${props.device.id}/alarm-summary?${qs.toString()}`
  const data = await api.get(url)
  alarmSummary.value = data
  lastUpdated.value = { ...lastUpdated.value, alarms: Date.now() }
}

async function refreshDriverInfo() {
  if (!props.device?.id) return
  refreshState.value = 'sending'
  try { await _fetchDriverInfo(); _ok('driver') }
  catch (e) { _fail(e?.message || '刷新失败') }
}
async function refreshAlarms() {
  if (!props.device?.id) return
  refreshState.value = 'sending'
  try { await _fetchAlarms(); _ok('alarms') }
  catch (e) { _fail(e?.message || '刷新失败') }
}
async function refreshDeviceFromParent() {
  refreshState.value = 'sending'
  try {
    // 等父组件 loadDevices 回灌 — 通过监听 props.device 变化判断完成
    const t0 = Date.now()
    emit('refresh-device')
    // 给父 2s 完成 (实际通常 < 200ms); 如果 detailDevice.id 没变, 视为成功
    await new Promise(r => setTimeout(r, 600))
    if (Date.now() - t0 < 2500) _ok('device')
  } catch (e) { _fail(e?.message || '刷新失败') }
}

// 抽屉初次打开 / 切设备 — 并行加载 driver + alarms
async function loadAll() {
  if (!props.device?.id) return
  refreshState.value = 'sending'
  try {
    await Promise.all([_fetchDriverInfo(), _fetchAlarms()])
    _ok('driver')
  } catch (e) { _fail(e?.message || '加载失败') }
}

// 按当前 tab 选刷新动作
function onRefreshCurrent() {
  if (refreshState.value === 'sending') return
  if (activeTab.value === 'device') return refreshDeviceFromParent()
  if (activeTab.value === 'alarms') return refreshAlarms()
  // driver / params tab 共用 driverInfo
  return refreshDriverInfo()
}

const refreshTooltip = computed(() => {
  if (refreshState.value === 'sending') return '刷新中…'
  if (refreshState.value === 'synced') return '已刷新'
  if (refreshState.value === 'error') return refreshMsg.value || '刷新失败'
  const map = { device: '设备信息', driver: '驱动基本信息', params: '设备参数', alarms: '告警' }
  return '刷新当前页 (' + (map[activeTab.value] || '当前') + ')'
})

function tabLastUpdatedKey(tab) {
  if (tab === 'device') return 'device'
  if (tab === 'alarms') return 'alarms'
  if (tab === 'driver') return 'driver'
  if (tab === 'params') return 'params'
  return null
}
function formatAgo(ms) {
  if (!ms) return ''
  // 引用 now ref 触发响应式重算
  const diff = Math.max(0, now.value - ms)
  if (diff < 5000) return '刚刚'
  if (diff < 60000) return Math.floor(diff / 1000) + ' 秒前'
  if (diff < 3600000) return Math.floor(diff / 60000) + ' 分钟前'
  return Math.floor(diff / 3600000) + ' 小时前'
}
const lastUpdatedLabel = computed(() => {
  const key = tabLastUpdatedKey(activeTab.value)
  const ts = key ? lastUpdated.value[key] : null
  return ts ? '上次更新 ' + formatAgo(ts) : ''
})

watch(() => props.visible, (v) => {
  if (v && props.device) {
    activeTab.value = 'device'
    lastUpdated.value = {}
    refreshState.value = 'idle'
    loadAll()
  } else if (!v) {
    driverInfo.value = null
    alarmSummary.value = null
    expandedCodes.value = new Set()
    lastUpdated.value = {}
  }
})
watch(() => props.device?.id, () => {
  if (!props.visible) return
  lastUpdated.value = {}
  refreshState.value = 'idle'
  loadAll()
})
// 切告警时间窗只重拉 alarms, 不再拖驱动
watch(alarmRange, () => { if (props.visible) refreshAlarms() })

onMounted(() => { _nowTimer = setInterval(() => { now.value = Date.now() }, 10000) })
onBeforeUnmount(() => { if (_nowTimer) clearInterval(_nowTimer) })

function handleClose() { emit('update:visible', false) }
function handleEdit() { emit('edit', props.device); emit('update:visible', false) }

// G-026: 参数下发状态机 + 轮询比对
// 状态: idle (默认) → sending (PATCH inflight) → confirming (轮询比对真实值)
//                                    ├→ synced (匹配, 1.5s 后回 idle)
//                                    ├→ timeout (超时, 等下一轮 query 兜底)
//                                    └→ error (HTTP / driver / 网关失败)
// sim driver 周期 60s → 超时 30s; channel driver 周期 120s → 超时 60s.
const paramStates = ref({})       // paramCode → state
const paramEditing = ref({})      // paramCode → 用户提交的目标值 (字符串)
const paramMsg = ref({})          // paramCode → 错误消息或额外文字
const paramTimers = {}            // paramCode → { interval, startedAt }

function statusOf(code) { return paramStates.value[code] || 'idle' }
function statusLabelOf(code) {
  const s = statusOf(code)
  if (s === 'sending') return '发送中'
  if (s === 'confirming') return '等设备'
  if (s === 'synced') return '已生效'
  if (s === 'timeout') return '超时'
  if (s === 'error') return '失败'
  return ''
}
function statusTitleOf(code) {
  const s = statusOf(code)
  const m = paramMsg.value[code]
  if (s === 'idle') return ''
  if (s === 'sending') return '正在下发到驱动…'
  if (s === 'confirming') return '驱动已接受, 正等设备回包确认真实生效值'
  if (s === 'synced') return '设备已回包, 真实值已与下发值一致'
  if (s === 'timeout') return '超时未确认; 下次驱动轮询会重试比对'
  if (s === 'error') return m || '下发失败'
  return m || ''
}

function getEditValue(p) {
  const ed = paramEditing.value[p.param_code]
  return ed !== undefined ? ed : p.current_value
}
function isLocked(code) {
  const s = statusOf(code)
  return s === 'sending' || s === 'confirming'
}

// "0,30" / "-20,10" / "1.1,10" → {min, max}; "" / null / "a,b" → null
function parseValScope(s) {
  if (!s || typeof s !== 'string') return null
  const parts = s.split(',').map(x => x.trim()).filter(Boolean)
  if (parts.length !== 2) return null
  const a = Number(parts[0]), b = Number(parts[1])
  if (!Number.isFinite(a) || !Number.isFinite(b)) return null
  return { min: Math.min(a, b), max: Math.max(a, b) }
}

// G-026 #1: 用 ~ 连接 min~max; valType=1 标整数. e.g. "整数 0 ~ 30" / "-20 ~ 10"
function rangeHint(p) {
  const sc = parseValScope(p.val_scope)
  const isInt = p.val_type === '1'
  if (!sc) return isInt ? '整数' : ''
  const fmt = (n) => (Number.isInteger(n) ? String(n) : n.toFixed(1))
  const range = `${fmt(sc.min)} ~ ${fmt(sc.max)}`
  return isInt ? `整数 ${range}` : range
}

// 超时阈值: 看驱动 name 区分 sim / channel
function confirmTimeoutMs() {
  const name = (driverInfo.value?.driver?.name || '').toLowerCase()
  if (name.includes('channel')) return 60000
  return 30000
}

function commitToggle(p, ev) {
  const newVal = ev?.target?.checked ? '1' : '0'
  commit(p, newVal)
}
function commitFromInput(p, ev) {
  const raw = ev?.target?.value ?? ''
  const trimmed = String(raw).trim()
  // 空 -> 用 default 现值, 不下发
  if (trimmed === '' || trimmed === String(p.current_value ?? '')) {
    // 用户没改, 重置编辑 buffer
    if (paramEditing.value[p.param_code] !== undefined) {
      const e = { ...paramEditing.value }; delete e[p.param_code]; paramEditing.value = e
    }
    return
  }
  // G-026 #4: valType=1 整数校验. 反编译铁证: MNBUtil.pmap 所有 RW paramCode
  // 编码方式为 1 或 7 (都是整数), 没有编码 5 (×100 定点). 小数会让 driver
  // Integer.parseInt 抛 NumberFormatException → SET 静默丢弃, 前端轮询超时.
  if (p.val_type === '1') {
    const n = Number(trimmed)
    if (!Number.isFinite(n)) {
      setError(p.param_code, '不是合法数字')
      ev.target.value = p.current_value ?? ''
      return
    }
    if (!Number.isInteger(n)) {
      setError(p.param_code, '需要整数 (驱动不支持小数)')
      ev.target.value = p.current_value ?? ''
      return
    }
    const sc = parseValScope(p.val_scope)
    if (sc && (n < sc.min || n > sc.max)) {
      setError(p.param_code, `超出范围 ${sc.min} ~ ${sc.max}`)
      ev.target.value = p.current_value ?? ''
      return
    }
    commit(p, String(n))
  } else {
    commit(p, trimmed)
  }
}

function setError(code, msg) {
  paramStates.value = { ...paramStates.value, [code]: 'error' }
  paramMsg.value = { ...paramMsg.value, [code]: msg }
  // 3s 后回 idle, 让用户重试
  setTimeout(() => {
    if (paramStates.value[code] === 'error') {
      const s = { ...paramStates.value }; delete s[code]; paramStates.value = s
    }
  }, 3000)
}

async function commit(p, newVal) {
  const code = p.param_code
  // 防重复点击
  if (isLocked(code)) return
  paramEditing.value = { ...paramEditing.value, [code]: newVal }
  paramStates.value = { ...paramStates.value, [code]: 'sending' }
  paramMsg.value = { ...paramMsg.value, [code]: '' }
  try {
    const result = await api.patch(`/api/devices/${props.device.id}/params`, {
      params: [{ paramCode: code, paramValue: newVal }],
    })
    if (result?.success) {
      paramStates.value = { ...paramStates.value, [code]: 'confirming' }
      startConfirmPoll(code, newVal)
    } else {
      setError(code, result?.errorMsg || '驱动返回失败')
      // 回退编辑值, 让 UI 显示真实当前值
      const e = { ...paramEditing.value }; delete e[code]; paramEditing.value = e
    }
  } catch (e) {
    setError(code, e?.message || String(e))
    const ed = { ...paramEditing.value }; delete ed[code]; paramEditing.value = ed
  }
}

function clearPollTimer(code) {
  const t = paramTimers[code]
  if (t?.interval) clearInterval(t.interval)
  delete paramTimers[code]
}

function startConfirmPoll(code, targetVal) {
  clearPollTimer(code)
  const timeout = confirmTimeoutMs()
  const startedAt = Date.now()
  const target = String(targetVal)
  const interval = setInterval(async () => {
    if (Date.now() - startedAt > timeout) {
      clearPollTimer(code)
      paramStates.value = { ...paramStates.value, [code]: 'timeout' }
      paramMsg.value = { ...paramMsg.value, [code]: '设备未回包确认' }
      return
    }
    try {
      const di = await api.get(`/api/devices/${props.device.id}/driver-info`)
      driverInfo.value = di
      const p = (di.params || []).find(x => x.param_code === code)
      if (p && String(p.current_value) === target) {
        clearPollTimer(code)
        paramStates.value = { ...paramStates.value, [code]: 'synced' }
        // 1.5s 后回 idle 并清编辑 buffer (current_value 已是新值)
        setTimeout(() => {
          if (paramStates.value[code] === 'synced') {
            const s = { ...paramStates.value }; delete s[code]; paramStates.value = s
            const ed = { ...paramEditing.value }; delete ed[code]; paramEditing.value = ed
          }
        }, 1500)
      }
    } catch { /* poll 失败静默, 下次再试 */ }
  }, 2000)
  paramTimers[code] = { interval, startedAt }
}

function clearAllPolls() {
  for (const code of Object.keys(paramTimers)) clearPollTimer(code)
}

// 抽屉关闭 / 切设备时清掉所有 timer 跟状态, 防内存泄漏 + 视觉残留
watch(() => props.visible, (v) => {
  if (!v) {
    clearAllPolls()
    paramStates.value = {}
    paramEditing.value = {}
    paramMsg.value = {}
  }
})
watch(() => props.device?.id, () => {
  clearAllPolls()
  paramStates.value = {}
  paramEditing.value = {}
  paramMsg.value = {}
})
onBeforeUnmount(clearAllPolls)
</script>

<style scoped>
.drawer-mask {
  position: fixed; inset: 0;
  background: rgba(0, 0, 0, 0.3);
  backdrop-filter: blur(2px);
  z-index: 550;
}

.drawer-panel {
  position: fixed;
  top: 0; right: 0; bottom: 0;
  width: 560px;
  max-width: 96vw;
  background: var(--white);
  box-shadow: -4px 0 24px rgba(0, 0, 0, 0.08);
  z-index: 560;
  display: flex; flex-direction: column;
  font-family: var(--font-cn);
}

.drawer-header {
  display: flex; align-items: center; justify-content: space-between;
  padding: 20px 24px;
  border-bottom: 1px solid var(--border-light);
  flex-shrink: 0;
}
.drawer-title-wrap {
  display: flex; align-items: center; gap: 12px;
  min-width: 0; flex: 1;
}
.drawer-title {
  font-size: 18px; font-weight: 600; color: var(--text);
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.drawer-header-actions { display: flex; gap: 4px; align-items: center; }
/* G-026: "上次更新 X 前" 小标签 — 仅 hover / 紧贴刷新按钮显示, 不要喧宾夺主 */
.refresh-ago {
  font-size: 11px; color: var(--text-3);
  padding: 0 6px;
  font-family: var(--font-cn);
  white-space: nowrap;
}

.btn-icon {
  width: 32px; height: 32px; border: none;
  border-radius: var(--radius-sm); background: transparent;
  color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  transition: all var(--duration) var(--ease);
  flex-shrink: 0;
}
.btn-icon:hover:not(:disabled) { background: var(--surface); color: var(--text); }
.btn-icon:disabled { opacity: 0.5; cursor: not-allowed; }
/* G-026: 刷新按钮状态着色 */
.btn-icon.refresh-sending { color: var(--accent); }
.btn-icon.refresh-synced { color: var(--success); }
.btn-icon.refresh-error { color: #dc2626; }
.spinning { animation: spin 1s linear infinite; }
@keyframes spin { from { transform: rotate(0); } to { transform: rotate(360deg); } }

/* Body is NfTabs host - takes remaining vertical space */
.drawer-body-wrap {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}
/* NfTabs header 自管左右 padding (原由 wrap 提供) */
.drawer-body-wrap :deep(.nf-tabs-header) {
  padding-left: 24px;
  padding-right: 24px;
}
.tab-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 12px 24px 20px;
  min-height: 0;
}

/* 字典状态条 (active_target 状态 / fallback 来源提示) */
.dict-banner {
  padding: 8px 12px;
  border-radius: 6px;
  font-size: 13px;
  margin-bottom: 12px;
  border-left: 3px solid transparent;
}
.dict-banner.warning {
  background: #fff7e6;
  border-left-color: #faad14;
  color: #ad6800;
}
.dict-banner.error {
  background: #fff1f0;
  border-left-color: #f5222d;
  color: #a8071a;
}
.dict-banner.info {
  background: #e6f4ff;
  border-left-color: #1677ff;
  color: #003a8c;
}

/* Sections */
.detail-section { padding: 14px 0; border-bottom: 1px dashed var(--border-light); }
.detail-section:last-child { border-bottom: none; }
.section-title {
  font-size: 13px; font-weight: 600;
  color: var(--text-3); letter-spacing: 0.5px;
  margin-bottom: 12px; text-transform: uppercase;
}
.section-title-row {
  display: flex; align-items: center; justify-content: space-between;
  margin-bottom: 12px;
}
.section-title-row .section-title { margin-bottom: 0; }

.detail-grid {
  display: grid; grid-template-columns: 1fr 1fr;
  gap: 14px 20px; margin: 0;
}
.detail-item { min-width: 0; }
.detail-item-wide { grid-column: 1 / -1; }
.detail-item dt {
  font-size: 12px; color: var(--text-3);
  margin-bottom: 4px; font-weight: 450;
}
.detail-item dd {
  font-size: 14px; color: var(--text);
  margin: 0; font-weight: 500;
  word-break: break-all; line-height: 1.5;
}
.detail-item dd.mono { font-family: var(--font-num); font-weight: 450; }
.mono { font-family: var(--font-num); }

/* Status badge */
.status-badge {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 3px 10px; border-radius: 12px;
  font-size: 12px; font-weight: 550;
}
.status-badge::before {
  content: ''; width: 6px; height: 6px; border-radius: 50%;
}
.status-badge.online { background: var(--success-bg); color: var(--success); }
.status-badge.online::before { background: var(--success); }
.status-badge.offline { background: var(--surface); color: var(--text-3); }
.status-badge.offline::before { background: var(--text-3); }
.status-badge.alert { background: var(--danger-bg); color: var(--danger); }
.status-badge.alert::before { background: var(--danger); }

.empty-inline {
  padding: 32px 20px; text-align: center;
  color: var(--text-3); font-size: 13px;
}

.model-chip {
  display: inline-block;
  padding: 2px 10px;
  margin: 0 6px 4px 0;
  border-radius: 10px;
  background: var(--accent-bg);
  color: var(--accent);
  font-size: 12px;
  font-family: var(--font-num);
}

/* Param table */
/* G-019.5: 参数分组 */
.param-group { margin-bottom: 18px; }
.param-group:last-child { margin-bottom: 0; }
.param-group-title {
  display: flex; align-items: center; gap: 6px;
  font-size: 13px; font-weight: 600;
  color: var(--text-2);
  margin: 0 0 8px;
  padding-bottom: 6px;
  border-bottom: 1px solid var(--border-light);
}
.param-group-icon { font-size: 14px; }
.param-group-count {
  font-size: 12px; font-weight: normal;
  color: var(--text-3);
  margin-left: auto;
}

.param-table { width: 100%; }
.param-head {
  display: grid;
  grid-template-columns: 1.4fr 1.3fr 1fr 70px 50px;
  padding: 10px 4px;
  font-size: 12px; font-weight: 600; color: var(--text-3);
  letter-spacing: 0.3px;
  border-bottom: 1px solid var(--border);
}
.param-row {
  display: grid;
  grid-template-columns: 1.4fr 1.3fr 1fr 70px 50px;
  align-items: center;
  padding: 10px 4px;
  border-bottom: 1px solid var(--border-light);
  font-size: 13px;
}
.param-row:hover { background: var(--surface-hover); }
.param-cell { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.param-cell.name { font-weight: 500; }
.param-cell.code { color: var(--text-2); font-size: 12px; }
.param-cell.value .value-has { color: var(--accent); font-weight: 600; }
.param-cell.value .value-none { color: var(--text-3); }
.param-cell.unit { color: var(--text-3); font-size: 12px; }
.param-cell.rw { text-align: right; }
.rw-badge {
  display: inline-block;
  padding: 1px 8px;
  border-radius: 8px;
  font-size: 11px;
  font-weight: 600;
  font-family: var(--font-num);
}
.rw-badge.readonly { background: var(--surface); color: var(--text-3); }
.rw-badge.writable { background: var(--accent-bg); color: var(--accent); }
/* G-024 Fix C: 参数下发按钮 */
.btn-mini-edit {
  padding: 2px 8px;
  font-size: 11px;
  border: 1px solid var(--accent);
  background: var(--white);
  color: var(--accent);
  border-radius: 4px;
  cursor: pointer;
  font-family: var(--font-cn);
  transition: all 0.15s ease;
}
.btn-mini-edit:hover:not(:disabled) { background: var(--accent); color: var(--white); }
.btn-mini-edit:disabled { opacity: 0.5; cursor: not-allowed; }

/* G-026: 参数行 — 内联编辑控件 + 状态指示 */
.param-cell.value { overflow: visible; }  /* 覆盖默认 hidden, 给输入框 / toggle 空间 */
.param-input {
  width: 100%; max-width: 80px;
  padding: 5px 8px; font-size: 13px;
  line-height: 1.2;
  font-family: var(--font-num);
  border: 1px solid var(--border);
  border-radius: 4px;
  background: var(--white);
  color: var(--text);
  transition: border-color 0.15s ease;
}
.param-input:hover:not(:disabled) { border-color: var(--accent); }
.param-input:focus { outline: none; border-color: var(--accent); box-shadow: 0 0 0 2px var(--accent-bg); }
.param-input:disabled { background: var(--surface); cursor: not-allowed; opacity: 0.6; }
.param-input::placeholder { color: var(--text-3); font-size: 11px; }

.param-switch { display: inline-flex; align-items: center; gap: 8px; cursor: pointer; user-select: none; }
.param-switch input { position: absolute; opacity: 0; pointer-events: none; width: 0; height: 0; }
.param-switch-track {
  position: relative;
  width: 30px; height: 16px;
  background: var(--text-3);
  border-radius: 8px;
  transition: background 0.2s ease;
  flex-shrink: 0;
}
.param-switch-thumb {
  position: absolute; top: 2px; left: 2px;
  width: 12px; height: 12px;
  background: var(--white);
  border-radius: 50%;
  box-shadow: 0 1px 2px rgba(0,0,0,0.2);
  transition: transform 0.2s ease;
}
.param-switch input:checked + .param-switch-track { background: var(--success, #10b981); }
.param-switch input:checked + .param-switch-track .param-switch-thumb { transform: translateX(14px); }
.param-switch input:disabled + .param-switch-track { opacity: 0.5; cursor: not-allowed; }
.param-switch-label { font-size: 12px; color: var(--text-2); min-width: 18px; }

.param-status {
  display: inline-flex; align-items: center; gap: 4px;
  justify-content: flex-end;
  font-size: 11px;
  font-weight: 600;
  white-space: nowrap;
}
.param-status-text { font-size: 11px; }
.param-status.status-idle { color: var(--text-3); }
.param-status.status-sending { color: var(--accent); }
.param-status.status-confirming { color: #d97706; /* amber */ }
.param-status.status-synced { color: var(--success, #10b981); }
.param-status.status-timeout { color: #d97706; }
.param-status.status-error { color: #dc2626; }
/* .spinning + @keyframes spin 已在 .btn-icon 区段定义 */

/* Alarm status */
.alarm-status-list { display: flex; flex-direction: column; gap: 8px; }
.alarm-status-row {
  display: grid;
  grid-template-columns: 1.2fr 1.3fr auto;
  align-items: center;
  padding: 10px 12px;
  background: var(--surface);
  border-radius: var(--radius-sm);
  font-size: 13px;
}
.alarm-name { font-weight: 500; }
.alarm-code { color: var(--text-3); font-size: 12px; }
.alarm-state {
  padding: 3px 10px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 550;
}
.alarm-state.ok { background: var(--success-bg); color: var(--success); }
.alarm-state.active { background: var(--danger-bg); color: var(--danger); }
.alarm-state.recovered { background: var(--accent-bg); color: var(--accent); }

/* Range switch */
.range-switch { display: inline-flex; gap: 2px; }
.range-btn {
  padding: 4px 10px;
  font-size: 12px;
  border: 1px solid var(--border);
  background: var(--white);
  color: var(--text-2);
  cursor: pointer;
  font-family: var(--font-cn);
  transition: all var(--duration) var(--ease);
}
.range-btn:first-child { border-radius: 6px 0 0 6px; }
.range-btn:last-child { border-radius: 0 6px 6px 0; }
.range-btn:not(:last-child) { border-right: none; }
.range-btn:hover { background: var(--surface); }
.range-btn.active {
  background: var(--accent);
  color: var(--white);
  border-color: var(--accent);
}

/* Alarm history */
.alarm-hist-list { display: flex; flex-direction: column; gap: 4px; }
.alarm-hist-row {
  display: grid;
  grid-template-columns: 160px 1fr auto;
  align-items: center;
  gap: 12px;
  padding: 8px 10px;
  border-bottom: 1px solid var(--border-light);
  font-size: 13px;
}
.alarm-hist-row:hover { background: var(--surface-hover); }
.alarm-hist-time { color: var(--text-3); font-size: 12px; }
.alarm-hist-name { font-weight: 500; }
.alarm-hist-status {
  padding: 2px 8px;
  border-radius: 10px;
  font-size: 11px;
  font-weight: 550;
}
.alarm-hist-status.hist-pending { background: var(--danger-bg); color: var(--danger); }
.alarm-hist-status.hist-processing { background: var(--accent-bg); color: var(--accent); }
.alarm-hist-status.hist-handled { background: var(--success-bg); color: var(--success); }

/* Footer */
.drawer-footer {
  display: flex; justify-content: flex-end; gap: 12px;
  padding: 16px 24px;
  border-top: 1px solid var(--border-light);
  flex-shrink: 0;
  background: var(--white);
}

.btn-primary {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 9px 18px; border: none;
  border-radius: var(--radius-btn);
  background: var(--black); color: var(--bg);
  font-size: 14px; font-weight: 600; cursor: pointer;
  font-family: var(--font-cn);
  transition: all var(--duration) var(--ease);
}
.btn-primary:hover { opacity: 0.85; }

.btn-secondary {
  padding: 9px 18px; border: 1px solid var(--border);
  border-radius: var(--radius-btn);
  background: var(--white); color: var(--text);
  font-size: 14px; cursor: pointer;
  font-family: var(--font-cn);
  transition: all var(--duration) var(--ease);
}
.btn-secondary:hover { background: var(--surface); }

/* Transitions */
.drawer-fade-enter-active,
.drawer-fade-leave-active { transition: opacity 0.25s ease; }
.drawer-fade-enter-from,
.drawer-fade-leave-to { opacity: 0; }

.drawer-slide-enter-active,
.drawer-slide-leave-active { transition: transform 0.28s cubic-bezier(0.4, 0, 0.2, 1); }
.drawer-slide-enter-from,
.drawer-slide-leave-to { transform: translateX(100%); }
.pre-line { white-space: pre-wrap; word-break: break-all; line-height: 1.5; }

/* Sprint 2.4: 位置归属徽章 */
.loc-mode-badge {
  display: inline-block;
  padding: 1px 8px;
  border-radius: 10px;
  font-size: 11px;
  font-weight: 500;
  margin-left: 8px;
  vertical-align: middle;
}
.mode-indoor {
  background: rgba(76, 175, 80, 0.12);
  color: #2e7d32;
}
.mode-outdoor {
  background: rgba(33, 150, 243, 0.12);
  color: #1565c0;
}

/* ── G-031.2 告警 Tab 管理员视角 ─────────────────────────────── */
.alarm-stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}
.stat-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.stat-card-active { border-color: rgba(239, 68, 68, 0.35); background: rgba(239, 68, 68, 0.04); }
.stat-card .stat-value { font-size: 24px; font-weight: 700; color: var(--text-1); line-height: 1; }
.stat-card-active .stat-value { color: #dc2626; }
.stat-card .stat-label { font-size: 13px; color: var(--text-2); font-weight: 500; }
.stat-card .stat-sub { font-size: 11px; color: var(--text-3); }

.code-list { display: flex; flex-direction: column; gap: 10px; }
.code-row {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 12px 14px;
}
.code-row.code-never { opacity: 0.55; }
.code-row.code-pending { border-color: rgba(239, 68, 68, 0.35); }
.code-row.code-processing { border-color: rgba(245, 158, 11, 0.4); }

.code-header { display: flex; align-items: center; gap: 8px; }
.code-state-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
.dot-pending { background: #ef4444; box-shadow: 0 0 0 3px rgba(239, 68, 68, 0.18); }
.dot-processing { background: #f59e0b; }
.dot-recovered { background: #10b981; }
.dot-never { background: #9ca3af; }

.code-name { font-weight: 600; color: var(--text-1); }
.code-code { font-size: 12px; color: var(--text-3); }
.code-state-tag {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 10px;
  font-weight: 500;
}
.tag-pending { background: rgba(239, 68, 68, 0.12); color: #dc2626; }
.tag-processing { background: rgba(245, 158, 11, 0.14); color: #d97706; }
.tag-recovered { background: rgba(16, 185, 129, 0.12); color: #059669; }
.tag-never { background: var(--surface-2); color: var(--text-3); }
.code-spacer { flex: 1; }

.code-meta {
  font-size: 12px;
  color: var(--text-2);
  margin-top: 6px;
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}
.code-meta b { color: var(--text-1); font-weight: 600; }
.code-meta-sep { color: var(--text-3); }

.timeline-container {
  margin: 12px 0 6px;
}
.timeline-track {
  position: relative;
  height: 14px;
  background: var(--surface-2);
  border-radius: 4px;
  overflow: visible;
}
.inst-bar { position: absolute; top: 0; height: 100%; border-radius: 3px; }
.inst-pending {
  background: linear-gradient(90deg, #ef4444, #dc2626);
  animation: tlpulse 2s ease-in-out infinite;
}
.inst-processing { background: #f59e0b; }
.inst-handled { background: #9ca3af; opacity: 0.7; }
@keyframes tlpulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.4); }
  50% { box-shadow: 0 0 0 4px rgba(239, 68, 68, 0); }
}
.event-dot {
  position: absolute;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  top: 50%;
  transform: translate(-50%, -50%);
  border: 1.5px solid #fff;
  z-index: 2;
}
.evt-occurred { background: #ef4444; }
.evt-cleared { background: #10b981; }
.evt-handled { background: #6366f1; }
.evt-reopened { background: #f97316; }

.timeline-axis {
  display: flex;
  justify-content: space-between;
  font-size: 11px;
  color: var(--text-3);
  margin-top: 6px;
}

.code-detail-toggle {
  margin-top: 10px;
  font-size: 12px;
  color: var(--text-2);
  cursor: pointer;
  user-select: none;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}
.code-detail-toggle:hover { color: var(--accent); }
.code-detail-toggle .caret { font-size: 10px; }

.instance-table {
  margin-top: 8px;
  border: 1px solid var(--border);
  border-radius: 6px;
  overflow: hidden;
  font-size: 12px;
}
.inst-row {
  display: grid;
  grid-template-columns: 1.4fr 1.4fr 0.9fr 0.7fr 0.8fr;
  padding: 6px 10px;
  gap: 8px;
  border-bottom: 1px solid var(--border);
}
.inst-row:last-child { border-bottom: none; }
.inst-row.inst-head { background: var(--surface-2); font-weight: 600; color: var(--text-2); }
.inst-row-pending { background: rgba(239, 68, 68, 0.04); }

/* ==================== 告警 tab v2 (2026-05-24 修订版 + 排版优化 r3) ==================== */
.alarm-tab-v2 { padding: 4px 0; }

.alarm-row-list {
  display: flex; flex-direction: column;
  gap: 10px;
  margin-top: 4px;
  /* 不再用整体大卡, 每行自己是卡 */
}

.alarm-row-v2 {
  background: #fff;
  border: 1px solid var(--border, #e5e7eb);
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04);
  transition: box-shadow 120ms;
}
.alarm-row-v2:hover { box-shadow: 0 2px 6px rgba(0, 0, 0, 0.06); }

.alarm-row-head {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 16px;
  cursor: pointer;
  user-select: none;
  background: #fff;
  transition: background 120ms;
}
.alarm-row-head:hover { background: #fafafa; }

.alarm-dot {
  width: 8px; height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}
.alarm-dot.dot-red {
  background: #ef4444;
  box-shadow: 0 0 0 3px rgba(239, 68, 68, 0.15);
}
.alarm-dot.dot-green { background: #22c55e; }

.alarm-row-name {
  font-size: 13px; font-weight: 500;
  color: var(--text, #111827);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 180px;
}
.alarm-row-code {
  font-size: 11px;
  color: var(--text-3, #9ca3af);
  font-family: var(--font-num, ui-monospace, monospace);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.alarm-row-spacer { flex: 1; }

.alarm-status-label {
  font-size: 11px;
  padding: 1px 7px;
  border-radius: 3px;
  font-weight: 500;
  white-space: nowrap;
  flex-shrink: 0;
}
.alarm-status-label.label-red { color: #b91c1c; background: #fee2e2; }
.alarm-status-label.label-gray { color: #6b7280; background: #f3f4f6; }
.ar-caret { color: var(--text-3, #9ca3af); font-size: 10px; flex-shrink: 0; }

/* DDP-S2: 字典外告警码标识 (admin 模式可见, user 模式 facade 不返回字典外项) */
.dict-out-chip {
  font-size: 11px;
  padding: 1px 7px;
  border-radius: 3px;
  font-weight: 500;
  white-space: nowrap;
  flex-shrink: 0;
  color: #92400e;
  background: #fef3c7;
  border: 1px solid #f59e0b;
}

.alarm-row-body {
  padding: 12px 16px 16px;
  background: #fff;
  border-top: 1px solid var(--border-light, #f3f4f6);
}

.alarm-info-block {
  margin-bottom: 12px;
}
.alarm-info-block-quiet {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px 14px;
  background: var(--surface, #f9fafb);
  border-radius: 6px;
  border: 1px solid var(--border-light, #f3f4f6);
}

.alarm-info-grid-2col {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px 18px;
  padding: 12px 14px;
  background: var(--surface, #f9fafb);
  border-radius: 6px;
  border: 1px solid var(--border-light, #f3f4f6);
}
.alarm-info-cell {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}
.alarm-info-cell-inline {
  flex-direction: row;
  align-items: baseline;
  gap: 10px;
}
.alarm-info-cell-inline .alarm-info-label { width: auto; flex-shrink: 0; }

.alarm-info-label {
  font-size: 11px;
  color: var(--text-3, #6b7280);
  line-height: 1.3;
}
.alarm-info-value {
  font-size: 13px;
  color: var(--text, #111827);
  line-height: 1.3;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.alarm-info-value.mono { font-family: var(--font-num, ui-monospace, monospace); font-size: 12px; }
.alarm-info-value b { font-weight: 600; }
.alarm-info-value.alarm-desc {
  color: var(--text-2, #4b5563);
  font-size: 12px;
  white-space: normal;
}
.alarm-info-value.status-active { color: #b91c1c; font-weight: 500; }

.alarm-event-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  margin-top: 8px;
  background: var(--surface, #f9fafb);
  border-radius: 6px;
  border: 1px solid var(--border-light, #f3f4f6);
}
.alarm-event-row .alarm-info-label { font-size: 11px; }

.alarm-event-id {
  font-family: var(--font-num, ui-monospace, monospace);
  color: #2563eb;
  font-size: 12px;
  font-weight: 500;
}

.alarm-icon-btn {
  background: #fff;
  border: 1px solid var(--border, #e5e7eb);
  padding: 2px 5px;
  border-radius: 4px;
  cursor: pointer;
  color: var(--text-3, #6b7280);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  line-height: 1;
  vertical-align: middle;
}
.alarm-icon-btn + .alarm-icon-btn { margin-left: 4px; }
.alarm-icon-btn:hover {
  background: var(--surface, #f3f4f6);
  border-color: #d1d5db;
  color: var(--text, #374151);
}

/* 时间线 */
.alarm-timeline {
  background: var(--surface, #f9fafb);
  border: 1px solid var(--border-light, #f3f4f6);
  border-radius: 6px;
  padding: 12px 14px;
  margin-bottom: 12px;
}
.alarm-timeline-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-2, #374151);
  margin-bottom: 12px;
}
.alarm-timeline-list { display: flex; flex-direction: column; gap: 14px; }
.alarm-timeline-node {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  position: relative;
  padding-left: 4px;
}
.alarm-timeline-node::before {
  content: '';
  position: absolute;
  left: 9px;
  top: 18px;
  bottom: -22px;
  width: 2px;
  background: #e5e7eb;
}
.alarm-timeline-node:last-child::before { display: none; }
.alarm-timeline-node.node-pending::before { background: #f3f4f6; }

.node-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  flex-shrink: 0;
  margin-top: 4px;
  z-index: 1;
  border: 2px solid #fff;
  box-sizing: content-box;
}
.node-done.node-red .node-dot { background: #ef4444; }
.node-done.node-orange .node-dot { background: #f97316; }
.node-done.node-green .node-dot { background: #22c55e; }
.node-done.node-gray .node-dot { background: #6b7280; }
.node-pending .node-dot {
  background: #fff;
  border: 2px solid #d1d5db;
}

.node-content { flex: 1; min-width: 0; }
.node-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 12px;
}
.node-label { font-weight: 500; color: var(--text, #111827); font-size: 13px; }
.node-pending .node-label { color: var(--text-3, #9ca3af); }
.node-time {
  font-size: 12px; color: var(--text-3, #6b7280);
  font-family: var(--font-num, ui-monospace, monospace);
}
.node-extra { font-size: 12px; color: var(--text-3, #6b7280); margin-top: 4px; }

.alarm-timeline-row td {
  padding: 0 !important;
  background: var(--surface, #fafbfc);
  border-top: 0 !important;
}
.alarm-timeline-row .alarm-timeline-inline {
  margin: 8px;
  border-radius: 4px;
}

/* 最近记录表 */
.alarm-hist-block { margin-top: 0; }
.hist-header {
  display: flex; align-items: center; justify-content: space-between;
  margin-bottom: 6px;
}
.hist-title { font-size: 12px; font-weight: 600; color: var(--text-2, #4b5563); }
.hist-range { display: flex; gap: 4px; }
.hist-range-btn {
  padding: 2px 8px; border: 1px solid var(--border, #d1d5db);
  background: #fff; color: var(--text-2, #4b5563);
  border-radius: 3px; font-size: 11px; cursor: pointer;
  line-height: 1.4;
}
.hist-range-btn:hover:not(.active) { background: var(--surface, #f9fafb); }
.hist-range-btn.active { background: var(--primary, #3b82f6); color: #fff; border-color: var(--primary, #3b82f6); }

.hist-tbl-wrap {
  max-height: 280px; overflow: auto;
  border: 1px solid var(--border, #e5e7eb); border-radius: 4px;
  background: #fff;
}
.hist-tbl { width: 100%; table-layout: fixed; border-collapse: collapse; font-size: 12px; background: #fff; }
.hist-tbl thead { position: sticky; top: 0; background: var(--surface, #f9fafb); z-index: 1; }
.hist-tbl th, .hist-tbl td {
  padding: 5px 8px; text-align: left;
  border-bottom: 1px solid var(--border-light, #f3f4f6);
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.hist-tbl th { font-weight: 600; color: var(--text-3, #6b7280); font-size: 11px; }
.hist-tbl td.mono { font-family: var(--font-num, ui-monospace, monospace); font-size: 11px; }
.hist-tbl tr.row-ongoing td { color: #b91c1c; }
.hist-tbl .th-actions, .hist-tbl .td-actions {
  text-align: right; white-space: nowrap;
}
.hist-tbl .td-actions .alarm-icon-btn { padding: 1px 4px; }
.hist-empty { text-align: center; color: var(--text-3, #9ca3af); padding: 20px 0 !important; white-space: normal !important; }

.status-pill {
  display: inline-block; padding: 1px 8px; border-radius: 10px;
  font-size: 10px; font-weight: 500;
}
.pill-v2-triggered    { background: #fee2e2; color: #b91c1c; }
.pill-v2-acknowledged { background: #fed7aa; color: #9a3412; }
.pill-v2-processing   { background: #fed7aa; color: #9a3412; }
.pill-v2-recovered    { background: #dcfce7; color: #166534; }
.pill-v2-resolved     { background: #dcfce7; color: #166534; }
.pill-v2-closed       { background: #e5e7eb; color: #4b5563; }
.pill-v2-ignored      { background: #f3f4f6; color: #9ca3af; }
.inst-status-pending { color: #dc2626; font-weight: 500; }
.inst-status-processing { color: #d97706; font-weight: 500; }
.inst-status-handled { color: var(--text-3); }

/* DDP-S1: level chip (与 AlarmRuleTemplates 一致) */
.level-chip {
  padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 500; display: inline-block;
}
.level-critical { background: #fef2f2; color: #b91c1c; }
.level-high     { background: #fff7ed; color: #c2410c; }
.level-medium   { background: #eff6ff; color: #1d4ed8; }
.level-low      { background: #f0fdf4; color: #15803d; }

</style>