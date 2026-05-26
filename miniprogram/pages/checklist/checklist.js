const { request } = require('../../utils/request');

Page({
  data: {
    plateNo: '',
    checkType: '',
    checkTypeLabel: '',
    items: [],
    categories: [],
    itemsByCategory: {},
    results: {},
    allChecked: false,
  },

  onLoad(options) {
    const labels = { daily: '日常例检', monthly: '月度检查', special: '专项检查' };
    this.setData({
      plateNo: options.plate_no || '',
      checkType: options.check_type || 'daily',
      checkTypeLabel: labels[options.check_type] || '日常例检',
    });
    this.loadItems();
  },

  async loadItems() {
    wx.showLoading({ title: '加载中...' });
    try {
      const res = await request(`/inspection-items?check_type=${this.data.checkType}`);
      if (res.code === 0) {
        const items = res.data;
        const categories = [...new Set(items.map((i) => i.category))];
        const itemsByCategory = {};
        categories.forEach((cat) => {
          itemsByCategory[cat] = items.filter((i) => i.category === cat);
        });
        this.setData({ items, categories, itemsByCategory });
      }
    } catch (err) {
      wx.showToast({ title: '加载检查项失败', icon: 'none' });
    } finally {
      wx.hideLoading();
    }
  },

  onItemChange(e) {
    const { itemNo, result, ossKey } = e.detail;
    const key = `results.${itemNo}`;
    this.setData({ [key]: { result, ossKey } });
    this.checkAllDone();
  },

  checkAllDone() {
    const done = this.data.items.length > 0 && this.data.items.every(
      (item) => this.data.results[item.itemNo] && this.data.results[item.itemNo].result
    );
    this.setData({ allChecked: done });
  },

  onPreview() {
    const items = this.data.items.map((item) => ({
      item_no: item.itemNo,
      content: item.content,
      result: (this.data.results[item.itemNo] || {}).result || '',
      oss_key: (this.data.results[item.itemNo] || {}).ossKey || '',
    }));
    wx.setStorageSync('checkResult', {
      plateNo: this.data.plateNo,
      checkType: this.data.checkType,
      items,
    });
    wx.navigateTo({ url: '/pages/confirm/confirm' });
  },
});
