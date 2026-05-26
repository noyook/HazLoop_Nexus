Component({
  properties: {
    plates: { type: Array, value: [] },
  },
  data: {
    selectedPlate: '',
  },
  methods: {
    onChange(e) {
      const plate = this.properties.plates[e.detail.value];
      this.setData({ selectedPlate: plate });
      this.triggerEvent('select', { plate });
    },
  },
});
