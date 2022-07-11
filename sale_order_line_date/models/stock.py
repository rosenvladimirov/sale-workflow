# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _

import logging
_logger = logging.getLogger(__name__)


class ProcurementRule(models.Model):
    """ A rule describe what a procurement should do; produce, buy, move, ... """
    _inherit = 'procurement.rule'

    requested_date_id = fields.Many2one("sale.order.line.dates", string="Requested dates plan")

    def _get_stock_move_values(self, product_id, product_qty, product_uom, location_id, name, origin, values, group_id):
        result = super(ProcurementRule, self)._get_stock_move_values(product_id, product_qty, product_uom, location_id, name, origin, values, group_id)
        if values.get('requested_date_id', False):
            result['requested_date_id'] = values['requested_date_id']
        return result


class StockMove(models.Model):
    _inherit = "stock.move"

    requested_date_id = fields.Many2one("sale.order.line.dates", string="Requested dates plan")

    @api.model
    def _prepare_merge_moves_distinct_fields(self):
        distinct_fields = super(StockMove, self)._prepare_merge_moves_distinct_fields()
        distinct_fields.append('requested_date_id')
        return distinct_fields

    @api.model
    def _prepare_merge_move_sort_method(self, move):
        move.ensure_one()
        keys_sorted = super(StockMove, self)._prepare_merge_move_sort_method(move)
        keys_sorted.append(move.requested_date_id.id)
        return keys_sorted


class ProcurementGroup(models.Model):
    _inherit = 'procurement.group'

    requested_date_id = fields.Many2one("sale.order.line.dates", string="Requested dates plan")


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    requested_date_id = fields.Many2one(related="group_id.requested_date_id", string="Requested dates plan", store=True)

    # @api.onchange('location_id')
    # @api.depends('move_lines')
    # def onchange_location_id(self):
    #     for record in self:
    #         if record.location_id:
    #             _logger.info("LOCATION %s" % record.location_id)
    #             for line in record.move_lines.filtered(lambda r: r.state not in ('done', 'cancel')):
    #                 _logger.info("LOCATION LINE %s" % line.location_id)
    #                 line.location_id = record.location_id
    #
    # @api.onchange('location_dest_id')
    # @api.depends('move_lines')
    # def onchange_location_dest_id(self):
    #     for record in self:
    #         if record.location_dest_id:
    #             for line in record.move_lines.filtered(lambda r: r.state not in ('done', 'cancel')):
    #                 line.location_dest_id = record.location_dest_id
