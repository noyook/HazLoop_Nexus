Page({
  data: {
    hazardNo: '',
    approvalId: '',
  },

  onLoad(options) {
    this.setData({
      hazardNo: options.hazard_no || '',
      approvalId: options.approval_id || '',
    });
  },

  onCopyApprovalId() {
    if (this.data.approvalId) {
      wx.setClipboardData({
        data: this.data.approvalId,
        success: () => wx.showToast({ title: '已复制' }),
      });
    }
  },

  onGoHistory() {
    wx.redirectTo({ url: '/pages/history/history' });
  },

  onGoHome() {
    wx.reLaunch({ url: '/pages/index/index' });
  },
});
