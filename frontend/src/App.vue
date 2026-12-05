<template>
  <div class="app-shell">
    <aside class="app-side">
      <h1 class="app-title">林火防控指挥调度系统</h1>
      <nav class="nav-list">
        <RouterLink v-for="item in navItems" :key="item.path" :to="item.path" class="nav-item">
          {{ item.label }}
        </RouterLink>
      </nav>
    </aside>
    <main class="app-main">
      <header class="app-head">
        <span class="head-desc">瞭望员、巡护队员和指挥长共同管理森林火险监测预警和扑救调度，记录火情信息和队伍部署，核验火险等级后发布禁火令并启动扑救响应。</span>
      </header>
      <RouterView :key="$route.path" />
    </main>
  </div>
</template>

<script setup lang="ts">
const navItems = [{ label: "运营概览", path: "/" }, { label: "数据链路看板", path: "/dashboard" }, { label: "瞭望塔登记", path: "/watchtower_reg" }, { label: "火险等级", path: "/fire_risk" }, { label: "巡护队伍", path: "/patrol_team" }, { label: "值守记录", path: "/duty_watch" }, { label: "火情报告", path: "/fire_report" }, { label: "扑救调度", path: "/dispatch_order" }, { label: "隔离带开设", path: "/fireline_build" }, { label: "装备使用", path: "/equipment_use" }, { label: "缺件领用", path: "/equipment_backorder" }, { label: "航空巡护", path: "/aerial_patrol" }, { label: "禁火令发布", path: "/fireban_issue" }, { label: "培训演练", path: "/training_exercise" }, { label: "气象站监测", path: "/weather_station" }, { label: "过火评估", path: "/burn_area" }, { label: "灾后恢复", path: "/rehab_plan" }, { label: "宣传行动", path: "/propaganda_camp" }, { label: "违规记录", path: "/violate_record" }, { label: "志愿者队伍", path: "/volunteer_team" }, { label: "经费支出", path: "/fund_expend" }]
</script>
