const { request } = require('../../utils/request');

Page({
  data: {
    checkResult: {},
    checkTypeLabel: '',
    summary: [
      { label: '符合', type: 'pass', count: 0 },
      { label: '不符合', type: 'fail', count: 0 },
      { label: '部分符合', type: 'partial', count: 0 },
    ],
    hazardLevel: 'general',
    submitting: false,
  },

  onLoad() {
    const result = wx.getStorageSync('checkResult');
    const labels = { daily: '日常例检', monthly: '月度检查', special: '专项检查' };
    this.setData({
      checkResult: result,
      checkTypeLabel: labels[result.checkType] || result.checkType,
    });
    this.calculateSummary(result.items);
  },

  calculateSummary(items) {
    if (!items || !items.length) return;
    const pass = items.filter((i) => i.result === 'pass').length;
    const fail = items.filter((i) => i.result === 'fail').length;
    const partial = items.filter((i) => i.result === 'partial').length;
    this.setData({
      summary: [
        { label: '符合', type: 'pass', count: pass },
        { label: '不符合', type: 'fail', count: fail },
        { label: '部分符合', type: 'partial', count: partial },
      ],
      hazardLevel: fail > 0 ? 'major' : 'general',
    });
  },

  async onSubmit() {
    this.setData({ submitting: true });
    try {
      const res = await request('/forms/vehicle-check', {
        method: 'POST',
        data: {
          plate_no: this.data.checkResult.plateNo,
          check_type: this.data.checkResult.checkType,
          items: this.data.checkResult.items,
          photos: [],
          remark: '',
        },
      });
      if (res.code === 0) {
        wx.removeStorageSync('checkResult');
        wx.redirectTo({
          url: `/pages/success/success?hazard_no=${res.data.hazard_no}&approval_id=${res.data.approval_id}`,
        });
      } else {
        wx.showToast({ title: res.message || '提交失败', icon: 'none' });
      }
    } catch (err) {
      wx.showToast({ title: '网络错误', icon: 'none' });
    } finally {
      this.setData({ submitting: false });
    }
  },
});
