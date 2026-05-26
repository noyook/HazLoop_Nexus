const { request } = require('../../utils/request');

Page({
  data: {
    plates: [],
    selectedPlate: '',
    checkTypes: [
      { label: '日常例检', value: 'daily', checked: true },
      { label: '月度检查', value: 'monthly', checked: false },
      { label: '专项检查', value: 'special', checked: false },
    ],
    selectedCheckType: 'daily',
    loading: false,
    canStart: false,
  },

  onLoad() {
    this.login();
  },

  async login() {
    try {
      const code = await this.getWxCode();
      const res = await request('/auth/wechat-mini', {
        method: 'POST',
        data: { code },
      });
      if (res.code === 0) {
        wx.setStorageSync('token', res.data.token);
        if (res.data.bound_plates && res.data.bound_plates.length > 0) {
          this.setData({ plates: res.data.bound_plates, canStart: true });
        } else {
          this.bindPhone();
        }
      }
    } catch (err) {
      console.error('登录失败', err);
    }
  },

  getWxCode() {
    return new Promise((resolve, reject) => {
      wx.login({
        success: (res) => resolve(res.code),
        fail: reject,
      });
    });
  },

  async bindPhone() {
    const that = this;
    wx.getPhoneNumber({
      success: async (res) => {
        wx.showModal({
          title: '绑定车牌',
          content: '请输入您的车牌号',
          editable: true,
          placeholderText: '如 沪A12345',
          success: async (modalRes) => {
            if (modalRes.confirm && modalRes.content) {
              try {
                const code = await that.getWxCode();
                await request('/auth/wechat-mini/bind', {
                  method: 'POST',
                  data: { code, phone: res.code, plate_no: modalRes.content },
                });
                wx.showToast({ title: '绑定成功' });
                that.onLoad();
              } catch (err) {
                wx.showToast({ title: '绑定失败', icon: 'none' });
              }
            }
          },
        });
      },
      fail: () => {
        wx.showToast({ title: '请授权手机号', icon: 'none' });
      },
    });
  },

  onPlateChange(e) {
    this.setData({ selectedPlate: this.data.plates[e.detail.value] });
  },

  onCheckTypeChange(e) {
    const value = e.currentTarget.dataset.value || e.target.dataset.value;
    const types = this.data.checkTypes.map((t) => ({
      ...t,
      checked: t.value === value,
    }));
    this.setData({ checkTypes: types, selectedCheckType: value });
  },

  onStartCheck() {
    if (!this.data.selectedPlate || !this.data.selectedCheckType) return;
    this.setData({ loading: true });
    wx.navigateTo({
      url: `/pages/checklist/checklist?plate_no=${this.data.selectedPlate}&check_type=${this.data.selectedCheckType}`,
      complete: () => this.setData({ loading: false }),
    });
  },
});
