Component({
  properties: {
    itemNo: { type: String, value: '' },
    content: { type: String, value: '' },
    standard: { type: String, value: '' },
  },
  data: {
    result: '',
    photoUrl: '',
    ossKey: '',
  },
  methods: {
    onSelect(e) {
      const value = e.currentTarget.dataset.value;
      this.setData({ result: value });
      if (value !== 'fail') {
        this.setData({ photoUrl: '', ossKey: '' });
        wx.showToast({ title: '已记录', icon: 'success' });
      }
      this.triggerEvent('change', {
        itemNo: this.properties.itemNo,
        result: value,
        ossKey: this.data.ossKey,
      });
    },
    onPhotoUploaded(e) {
      this.setData({
        photoUrl: e.detail.tempPath,
        ossKey: e.detail.ossKey,
      });
      this.triggerEvent('change', {
        itemNo: this.properties.itemNo,
        result: this.data.result,
        ossKey: e.detail.ossKey,
      });
    },
  },
});
