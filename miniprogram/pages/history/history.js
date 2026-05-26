const { request } = require('../../utils/request');

Page({
  data: {
    list: [],
    page: 1,
    pageSize: 20,
    total: 0,
    loading: false,
  },

  onLoad() {
    this.loadHistory();
  },

  onPullDownRefresh() {
    this.setData({ list: [], page: 1 });
    this.loadHistory().then(() => wx.stopPullDownRefresh());
  },

  onLoadMore() {
    if (this.data.list.length >= this.data.total) return;
    this.setData({ page: this.data.page + 1 });
    this.loadHistory();
  },

  async loadHistory() {
    this.setData({ loading: true });
    try {
      const res = await request(`/forms/history?page=${this.data.page}&size=${this.data.pageSize}`);
      if (res.code === 0) {
        this.setData({
          list: [...this.data.list, ...res.data.list],
          total: res.data.total,
        });
      }
    } catch (err) {
      wx.showToast({ title: '加载失败', icon: 'none' });
    } finally {
      this.setData({ loading: false });
    }
  },

  statusLabel(status) {
    const labels = { '发现': '待审批', '审批中': '审批中', '已通过': '已通过', '已驳回': '已驳回' };
    return labels[status] || status;
  },

  typeLabel(type) {
    const labels = { daily: '日常例检', monthly: '月度检查', special: '专项检查' };
    return labels[type] || type;
  },

  formatTime(iso) {
    if (!iso) return '';
    return iso.slice(0, 10) + ' ' + iso.slice(11, 16);
  },
});
